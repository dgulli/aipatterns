#!/usr/bin/env python3
"""Deploy an ADK agent to Gemini Enterprise Agent Platform (Agent Runtime).

Uses the deploy-from-source method via `agentplatform.Client.runtimes.create()`
which bundles source packages directly — no GCS staging bucket required.

Note on model location vs. deployment region:
`--region` controls where the Agent Runtime container is hosted (default
`us-central1`). `--model-location` sets `GOOGLE_CLOUD_LOCATION`
for Gemini model inference (default `global`, required for `gemini-3.8-flash`).

Usage:
    python scripts/deploy_agent.py \
        --agent-dir src/archetypes/foundational \
        --project-id my-gcp-project \
        --region us-central1 \
        --display-name "Foundational Agent"
"""

import argparse
import subprocess
from pathlib import Path

from agentplatform import types

# Standard AdkApp method declarations required by deploy-from-source in
# google-cloud-aiplatform >= 2.0 (agentplatform).
ADK_CLASS_METHODS: list[dict] = [
    {
        "name": "create_session",
        "api_mode": "",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
                "state": {"type": "object"},
            },
            "required": ["user_id"],
        },
    },
    {
        "name": "get_session",
        "api_mode": "",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
            },
            "required": ["user_id", "session_id"],
        },
    },
    {
        "name": "list_sessions",
        "api_mode": "",
        "parameters": {
            "type": "object",
            "properties": {"user_id": {"type": "string"}},
            "required": ["user_id"],
        },
    },
    {
        "name": "delete_session",
        "api_mode": "",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
            },
            "required": ["user_id", "session_id"],
        },
    },
    {
        "name": "async_create_session",
        "api_mode": "async",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
                "state": {"type": "object"},
            },
            "required": ["user_id"],
        },
    },
    {
        "name": "async_get_session",
        "api_mode": "async",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
            },
            "required": ["user_id", "session_id"],
        },
    },
    {
        "name": "async_list_sessions",
        "api_mode": "async",
        "parameters": {
            "type": "object",
            "properties": {"user_id": {"type": "string"}},
            "required": ["user_id"],
        },
    },
    {
        "name": "async_delete_session",
        "api_mode": "async",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
            },
            "required": ["user_id", "session_id"],
        },
    },
    {
        "name": "stream_query",
        "api_mode": "stream",
        "parameters": {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
            },
            "required": ["message", "user_id"],
        },
    },
    {
        "name": "async_stream_query",
        "api_mode": "async_stream",
        "parameters": {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "user_id": {"type": "string"},
                "session_id": {"type": "string"},
            },
            "required": ["message", "user_id"],
        },
    },
]


def export_requirements(agent_dir: Path) -> Path:
    """Export uv lockfile to a standalone requirements.txt for Agent Runtime."""
    req_file = agent_dir / "requirements.txt"
    result = subprocess.run(
        [
            "uv",
            "export",
            "--format",
            "requirements-txt",
            "--no-hashes",
            "--no-emit-project",
            "--no-emit-workspace",
        ],
        cwd=agent_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"uv export failed for {agent_dir}: {result.stderr}")
    req_file.write_text(result.stdout)
    return req_file


def _resolve_entrypoint(agent_dir: Path) -> tuple[list[str], str, str]:
    """Resolve source_packages, entrypoint_module, and entrypoint_object.

    If `agent_dir` is under `src/`, package all of `src` so cross-package
    imports (`from src.workflows.core...`) resolve cleanly in Agent Runtime.
    Prefer `app.py` (`AdkApp`) when present; fall back to `agent.py` (`root_agent`).
    """
    parts = agent_dir.parts
    use_app = (agent_dir / "app.py").exists()
    mod_suffix = "app" if use_app else "agent"
    obj_name = "app" if use_app else "root_agent"

    if "src" in parts:
        src_idx = parts.index("src")
        module_path = ".".join((*parts[src_idx:], mod_suffix))
        source_root = str(Path(*parts[: src_idx + 1]))
        return [source_root], module_path, obj_name

    return [str(agent_dir)], f"{agent_dir.name}.{mod_suffix}", obj_name


def _parse_labels(raw_labels: list[str] | None) -> dict[str, str]:
    """Parse repeatable --label key=value CLI arguments into a dict."""
    labels: dict[str, str] = {}
    for item in raw_labels or []:
        if "=" not in item:
            raise ValueError(f"Invalid label {item!r}: expected 'key=value' format.")
        key, value = item.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or not value:
            raise ValueError(
                f"Invalid label {item!r}: both key and value must be non-empty."
            )
        labels[key] = value
    return labels


def _build_identity_only_config(
    display_name: str,
    description: str = "",
    labels: dict[str, str] | None = None,
) -> dict:
    """Build a code-free config to mint an Agent Identity SPIFFE principal first.

    Used in the VPC-SC perimeter-first bootstrap flow so operators can
    allowlist the minted SPIFFE principal before pushing code via
    ``client.runtimes.update()``.
    """
    config: dict = {
        "display_name": display_name,
        "description": description or f"Identity-only runtime for {display_name}",
        "identity_type": types.IdentityType.AGENT_IDENTITY,
    }
    if labels:
        config["labels"] = dict(labels)
    return config


def _build_deploy_config(
    agent_dir: Path,
    display_name: str,
    description: str,
    req_file: str,
    network_attachment: str | None,
    dns_domain: str | None,
    dns_target_project: str | None,
    dns_target_network: str | None,
    min_instances: int,
    max_instances: int,
    agent_engine_id: str | None = None,
    enable_telemetry: bool = False,
    cpu: str | None = None,
    memory: str | None = None,
    container_concurrency: int | None = None,
    model_location: str | None = None,
    ingress_gateway: str | None = None,
    egress_gateway: str | None = None,
    labels: dict[str, str] | None = None,
) -> dict:
    """Build the deploy config dict for runtimes.create() / runtimes.update().

    Returns a config that always includes identity_type = AGENT_IDENTITY,
    ADK class_methods, and never includes service_account.

    Raises:
        ValueError: If both ``network_attachment`` (PSC interface) and an
            Agent Gateway (``ingress_gateway`` / ``egress_gateway``) are set.
            Agent Runtime rejects combining ``psc_interface_config`` and
            ``agent_gateway_config`` on the same agent with INVALID_ARGUMENT.
    """
    if network_attachment and (ingress_gateway or egress_gateway):
        raise ValueError(
            "psc_interface_config (--network-attachment) and "
            "agent_gateway_config (--ingress-gateway / --egress-gateway) "
            "are mutually exclusive on a single Agent Runtime instance. "
            "For gateway-governed private VPC egress, configure an "
            "AgentConnectivityTemplate on the egress Agent Gateway instead."
        )

    source_packages, entrypoint_module, entrypoint_object = _resolve_entrypoint(
        agent_dir
    )

    config: dict = {
        "display_name": display_name,
        "description": description or f"ADK agent deployed from {agent_dir}",
        "source_packages": source_packages,
        "entrypoint_module": entrypoint_module,
        "entrypoint_object": entrypoint_object,
        "requirements_file": req_file,
        "class_methods": ADK_CLASS_METHODS,
        "agent_framework": "google-adk",
        "min_instances": min_instances,
        "max_instances": max_instances,
        "identity_type": types.IdentityType.AGENT_IDENTITY,
    }

    if labels:
        config["labels"] = dict(labels)

    if model_location:
        config.setdefault("env_vars", {})["GOOGLE_CLOUD_LOCATION"] = model_location

    if agent_engine_id:
        config.setdefault("env_vars", {})["AGENT_ENGINE_ID"] = agent_engine_id

    if enable_telemetry:
        config.setdefault("env_vars", {}).update(
            {
                "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY": "true",
                "OTEL_SEMCONV_STABILITY_OPT_IN": "gen_ai_latest_experimental",
                "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "EVENT_ONLY",
            }
        )

    if cpu or memory:
        resource_limits: dict[str, str] = {}
        if cpu:
            resource_limits["cpu"] = cpu
        if memory:
            resource_limits["memory"] = memory
        config["resource_limits"] = resource_limits

    if container_concurrency is not None:
        config["container_concurrency"] = container_concurrency

    if ingress_gateway or egress_gateway:
        gw_config: dict = {}
        if ingress_gateway:
            gw_config["client_to_agent_config"] = {"agent_gateway": ingress_gateway}
        if egress_gateway:
            gw_config["agent_to_anywhere_config"] = {"agent_gateway": egress_gateway}
        config["agent_gateway_config"] = gw_config

    if network_attachment:
        psc_config: dict = {
            "network_attachment": network_attachment,
        }
        if dns_domain and dns_target_project and dns_target_network:
            psc_config["dns_peering_configs"] = [
                {
                    "domain": dns_domain,
                    "target_project": dns_target_project,
                    "target_network": dns_target_network,
                },
            ]
        config["psc_interface_config"] = psc_config

    return config


def create_identity_only_runtime(
    project_id: str,
    region: str,
    display_name: str,
    description: str = "",
    labels: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Create an identity-only Agent Runtime without deploying code.

    Returns:
        Tuple of ``(resource_name, effective_identity)``.
    """
    import agentplatform

    client = agentplatform.Client(project=project_id, location=region)
    config = _build_identity_only_config(
        display_name=display_name,
        description=description,
        labels=labels,
    )
    print(f"Creating identity-only runtime {display_name}...")
    remote_agent = client.runtimes.create(config=config)
    resource_name = remote_agent.api_resource.name
    spec = getattr(remote_agent.api_resource, "spec", None)
    effective_identity = getattr(spec, "effective_identity", "") or ""
    print(f"Created identity-only runtime: {resource_name}")
    if effective_identity:
        print(f"Effective identity: {effective_identity}")
    return resource_name, effective_identity


def deploy_agent(
    agent_dir: str,
    project_id: str,
    region: str,
    display_name: str,
    description: str = "",
    network_attachment: str | None = None,
    min_instances: int = 1,
    max_instances: int = 5,
    dns_domain: str | None = None,
    dns_target_project: str | None = None,
    dns_target_network: str | None = None,
    agent_engine_id: str | None = None,
    enable_telemetry: bool = False,
    cpu: str | None = None,
    memory: str | None = None,
    container_concurrency: int | None = None,
    model_location: str = "global",
    ingress_gateway: str | None = None,
    egress_gateway: str | None = None,
    labels: dict[str, str] | None = None,
    update_resource_name: str | None = None,
) -> str:
    """Deploy an agent from source files to Agent Runtime.

    When ``update_resource_name`` is provided, updates that existing runtime
    in place via ``client.runtimes.update()`` (preserving its SPIFFE Agent
    Identity principal). Otherwise creates a new runtime via
    ``client.runtimes.create()``.

    Returns the reasoning engine resource name.
    """
    import agentplatform

    from src.integrations.common import resolve_agent_resource_name

    agent_path = Path(agent_dir)
    if not agent_path.exists():
        raise SystemExit(f"Error: Agent directory {agent_dir} does not exist")

    req_file = export_requirements(agent_path)

    try:
        client = agentplatform.Client(project=project_id, location=region)

        config = _build_deploy_config(
            agent_dir=agent_path,
            display_name=display_name,
            description=description,
            req_file=str(req_file),
            network_attachment=network_attachment,
            dns_domain=dns_domain,
            dns_target_project=dns_target_project,
            dns_target_network=dns_target_network,
            min_instances=min_instances,
            max_instances=max_instances,
            agent_engine_id=agent_engine_id,
            enable_telemetry=enable_telemetry,
            cpu=cpu,
            memory=memory,
            container_concurrency=container_concurrency,
            model_location=model_location,
            ingress_gateway=ingress_gateway,
            egress_gateway=egress_gateway,
            labels=labels,
        )

        if update_resource_name:
            target_name = resolve_agent_resource_name(
                update_resource_name,
                project=project_id,
                region=region,
            )
            print(f"Updating {target_name} from {agent_dir}...")
            remote_agent = client.runtimes.update(name=target_name, config=config)
        else:
            print(f"Deploying {display_name} from {agent_dir}...")
            remote_agent = client.runtimes.create(config=config)

        resource_name = remote_agent.api_resource.name
        print(f"Deployed: {resource_name}")
        return resource_name
    finally:
        # Always clean up generated requirements.txt even if deploy fails
        req_file.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy ADK agent to Agent Runtime")
    parser.add_argument(
        "--agent-dir",
        default=None,
        help="Agent source directory (required unless --identity-only is set).",
    )
    parser.add_argument("--project-id", required=True)
    parser.add_argument(
        "--region",
        default="us-central1",
        help="GCP region where Agent Runtime is deployed (default: us-central1).",
    )
    parser.add_argument(
        "--model-location",
        default="global",
        help=(
            "Location set in GOOGLE_CLOUD_LOCATION for Gemini inference "
            "(default: global, required for Gemini 3.x models such as "
            "gemini-3.8-flash)."
        ),
    )
    parser.add_argument("--display-name", required=True)
    parser.add_argument("--description", default="")
    parser.add_argument("--network-attachment", default=None)
    parser.add_argument(
        "--dns-domain",
        default=None,
        help="Private DNS domain for peering",
    )
    parser.add_argument(
        "--dns-target-project",
        default=None,
        help="VPC host project for DNS peering",
    )
    parser.add_argument(
        "--dns-target-network",
        default=None,
        help="VPC network name for DNS peering",
    )
    parser.add_argument("--min-instances", type=int, default=1)
    parser.add_argument("--max-instances", type=int, default=5)
    parser.add_argument(
        "--cpu",
        default=None,
        help="Optional CPU limit per container instance (e.g. '4').",
    )
    parser.add_argument(
        "--memory",
        default=None,
        help="Optional memory limit per container instance (e.g. '8Gi').",
    )
    parser.add_argument(
        "--container-concurrency",
        type=int,
        default=None,
        help="Optional max concurrent requests per container instance (e.g. 9).",
    )
    parser.add_argument(
        "--ingress-gateway",
        default=None,
        help="Optional Client-to-Agent Agent Gateway resource ID.",
    )
    parser.add_argument(
        "--egress-gateway",
        default=None,
        help="Optional Agent-to-Anywhere Agent Gateway resource ID.",
    )
    parser.add_argument(
        "--label",
        action="append",
        dest="labels",
        default=None,
        help="FinOps label in key=value format (repeatable).",
    )
    parser.add_argument(
        "--identity-only",
        action="store_true",
        default=False,
        help=(
            "Create a code-free Agent Runtime to mint a SPIFFE Agent Identity "
            "principal inside a VPC-SC perimeter before pushing code."
        ),
    )
    parser.add_argument(
        "--update-resource-name",
        default=None,
        help=(
            "Existing Reasoning Engine ID or full resource name to update in "
            "place via client.runtimes.update() (preserves SPIFFE identity)."
        ),
    )
    parser.add_argument(
        "--agent-engine-id",
        default=None,
        help="Reasoning engine ID to set as AGENT_ENGINE_ID env var in the deployment.",
    )
    parser.add_argument(
        "--enable-telemetry",
        action="store_true",
        default=False,
        help="Enable OpenTelemetry instrumentation for Agent Runtime.",
    )

    args = parser.parse_args()

    try:
        labels = _parse_labels(args.labels)
    except ValueError as exc:
        parser.error(str(exc))

    if args.identity_only:
        if args.update_resource_name:
            parser.error(
                "--identity-only cannot be combined with --update-resource-name."
            )
        resource_name, effective_identity = create_identity_only_runtime(
            project_id=args.project_id,
            region=args.region,
            display_name=args.display_name,
            description=args.description,
            labels=labels or None,
        )
        print(f"RESOURCE_NAME={resource_name}")
        if effective_identity:
            print(f"EFFECTIVE_IDENTITY={effective_identity}")
        return

    if not args.agent_dir:
        parser.error("--agent-dir is required unless --identity-only is set.")

    resource_name = deploy_agent(
        agent_dir=args.agent_dir,
        project_id=args.project_id,
        region=args.region,
        display_name=args.display_name,
        description=args.description,
        network_attachment=args.network_attachment,
        min_instances=args.min_instances,
        max_instances=args.max_instances,
        dns_domain=args.dns_domain,
        dns_target_project=args.dns_target_project,
        dns_target_network=args.dns_target_network,
        agent_engine_id=args.agent_engine_id,
        enable_telemetry=args.enable_telemetry,
        cpu=args.cpu,
        memory=args.memory,
        container_concurrency=args.container_concurrency,
        model_location=args.model_location,
        ingress_gateway=args.ingress_gateway,
        egress_gateway=args.egress_gateway,
        labels=labels or None,
        update_resource_name=args.update_resource_name,
    )

    print(f"RESOURCE_NAME={resource_name}")


if __name__ == "__main__":
    main()
