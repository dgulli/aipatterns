# Contract: Deploy Config Shape

**Feature**: `013-agent-identity` | **Date**: 2026-04-24

Defines the expected shape of the config dict produced by `_build_deploy_config()` in
`scripts/deploy_agent.py` and validated by `tests/contract/test_deploy_config.py`.

---

## Function under contract

```python
# scripts/deploy_agent.py
def _build_deploy_config(
    agent_dir: str,
    display_name: str,
    description: str,
    req_file: str,
    network_attachment: str | None,
    dns_domain: str | None,
    dns_target_project: str | None,
    dns_target_network: str | None,
    min_instances: int,
    max_instances: int,
) -> dict:
    ...
```

---

## Required keys (always present)

| Key | Type | Value / constraint |
|-----|------|--------------------|
| `display_name` | `str` | equals `display_name` argument |
| `description` | `str` | non-empty string |
| `source_packages` | `list[str]` | contains `str(agent_dir)` |
| `entrypoint_module` | `str` | matches `{agent_dir_name}.agent` |
| `entrypoint_object` | `str` | equals `"root_agent"` |
| `requirements_file` | `str` | equals `req_file` argument |
| `agent_framework` | `str` | equals `"google-adk"` |
| `min_instances` | `int` | equals `min_instances` argument |
| `max_instances` | `int` | equals `max_instances` argument |
| `identity_type` | `IdentityType` | equals `types.IdentityType.AGENT_IDENTITY` |

## Forbidden keys (must never be present)

| Key | Reason |
|-----|--------|
| `service_account` | Replaced by `identity_type`; presence indicates a regression |

## Conditional key: `psc_interface_config`

Present only when `network_attachment` is not `None`.

```python
{
    "psc_interface_config": {
        "network_attachment": str,   # equals network_attachment argument
        # dns_peering_configs present only when all three DNS args are non-None:
        "dns_peering_configs": [
            {
                "domain": str,
                "target_project": str,
                "target_network": str,
            }
        ],
    }
}
```

---

## Contract test matrix

| Test | Condition | Assertion |
|------|-----------|-----------|
| `test_identity_type_present` | Always | `config["identity_type"] == types.IdentityType.AGENT_IDENTITY` |
| `test_service_account_absent` | Always | `"service_account" not in config` |
| `test_required_keys_present` | Always | All required keys listed above are present |
| `test_psc_config_absent_without_network_attachment` | `network_attachment=None` | `"psc_interface_config" not in config` |
| `test_psc_config_present_with_network_attachment` | `network_attachment="projects/p/..."` | `config["psc_interface_config"]["network_attachment"]` is set |
