# Pattern C: external interactions via MCP

## What you'll learn

- How MCP servers are deployed to Cloud Run with internal-only networking
- How the SharePoint connector's 3 tools work (list sites, get content, get file)
- The Workload Identity Federation token exchange flow: GCP OIDC to Entra ID to Microsoft Graph
- Why there are zero stored credentials in this entire chain
- How agents discover and call MCP tools

## What MCP is and why it matters

Model Context Protocol (MCP) is a standard for giving AI agents access to tools and data sources. Instead of hardcoding API calls into your agent, you deploy a tool server that speaks MCP, and the agent discovers available tools at runtime. Think of it like a USB port for AI -- plug in a connector and the agent automatically knows what it can do.

In AIPatterns, MCP servers run on Cloud Run. They're regular HTTP services that happen to speak the MCP protocol (specifically, FastMCP's streamable HTTP transport). Agents connect to them using ADK's `McpToolset`, which handles discovery, schema negotiation, and invocation.

The reference implementation is a SharePoint connector. It lets agents search SharePoint sites, browse document libraries, and read file contents -- all through Microsoft Graph API, authenticated via Workload Identity Federation with zero stored credentials.

## The Cloud Run deployment

The Terraform module at `terraform/modules/pattern-c-external/main.tf` deploys an MCP server as a Cloud Run v2 service. Here's what makes it secure:

```hcl
resource "google_cloud_run_v2_service" "mcp_server" {
  name     = var.service_name
  project  = var.project_id
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_ONLY"

  template {
    service_account = var.mcp_server_sa_email

    containers {
      image = var.image_url
      ports {
        container_port = 8080
      }
      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 5
    }
  }
}
```

Three things to notice:

**`INGRESS_TRAFFIC_INTERNAL_ONLY`** -- the MCP server is not accessible from the public internet. Only services within the same GCP project or VPC can reach it. This is the first layer of defense.

**Scale to zero** -- `min_instance_count = 0` means the service doesn't cost anything when no one's using it. When an agent calls a tool, Cloud Run spins up an instance in seconds. For a non-production catalog of patterns, this is the right tradeoff.

**IAM invoker bindings** -- the module uses `for_each` to grant `roles/run.invoker` to a list of service accounts:

```hcl
resource "google_cloud_run_v2_service_iam_member" "invokers" {
  for_each = toset(var.invoker_sa_emails)
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.mcp_server.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${each.value}"
}
```

In the dev environment, `invoker_sa_emails` contains just the Agent Engine service account. This means only your deployed agents can call the MCP server. Add more service accounts to the list to grant access to other callers.

## The SharePoint connector

The MCP server itself lives at `src/connectors/sharepoint/server.py`. It uses [FastMCP](https://github.com/jlowin/fastmcp) -- a lightweight Python library for building MCP servers. The entire server is one file:

```python
mcp = FastMCP(
    name="sharepoint-connector",
    instructions=(
        "Access SharePoint sites and content. "
        "Use list_sites to discover available sites, "
        "then get_site_content to retrieve documents."
    ),
)
```

That `instructions` string is important. When an agent connects via `McpToolset`, it receives these instructions along with the tool schemas. The LLM uses the instructions to understand when and how to use the tools. Good instructions mean the agent makes better tool choices.

### Tool 1: list_sites

```python
@mcp.tool()
def list_sites(search_query: str = "") -> list[dict]:
    """List available SharePoint sites."""
    import httpx
    url = f"{GRAPH_BASE_URL}/sites"
    params = {"search": search_query} if search_query else None
    resp = httpx.get(url, params=params, headers=_graph_headers())
    resp.raise_for_status()
    data = resp.json()
    return [
        {"id": site["id"], "name": site.get("displayName", ""), "webUrl": site.get("webUrl", "")}
        for site in data.get("value", [])
    ]
```

This is the discovery tool. An agent calls it with an optional search term and gets back a list of SharePoint sites with their IDs, names, and URLs. The `@mcp.tool()` decorator registers it with FastMCP, which handles schema generation from the type hints and docstring.

### Tool 2: get_site_content

```python
@mcp.tool()
def get_site_content(site_id: str, path: str = "/") -> list[dict]:
    """Get content from a SharePoint site."""
    import httpx
    url = f"{GRAPH_BASE_URL}/sites/{site_id}/drive/root:{path}:/children"
    resp = httpx.get(url, headers=_graph_headers())
    resp.raise_for_status()
    data = resp.json()
    return [
        {"name": item.get("name", ""), "type": ("folder" if "folder" in item else "file"),
         "webUrl": item.get("webUrl", ""), "size": item.get("size", 0)}
        for item in data.get("value", [])
    ]
```

Given a site ID and a path, this lists the files and folders at that location. The agent typically calls `list_sites` first to find the right site, then `get_site_content` to browse its document library.

### Tool 3: get_file_content

```python
@mcp.tool()
def get_file_content(site_id: str, item_id: str) -> str:
    """Get the text content of a file from SharePoint."""
    import httpx
    url = f"{GRAPH_BASE_URL}/sites/{site_id}/drive/items/{item_id}/content"
    resp = httpx.get(url, headers=_graph_headers(), follow_redirects=True)
    resp.raise_for_status()
    return resp.text[:10000]  # Limit response size
```

This downloads the actual file content, truncated to 10KB. The truncation is a safety measure -- you don't want a 50MB Excel file blowing up your agent's context window. `follow_redirects=True` is required because Graph API returns a 302 redirect to the actual file content URL.

## The WIF token exchange flow

Here's the part that makes security people happy. There are zero Azure credentials stored anywhere -- no client secrets, no certificates, no tokens in environment variables. The entire authentication chain is based on federated identity.

```mermaid
sequenceDiagram
    participant Agent as ADK Agent<br/>(Agent Engine)
    participant MCP as MCP Server<br/>(Cloud Run)
    participant Meta as GCP Metadata<br/>Server
    participant Entra as Microsoft<br/>Entra ID
    participant Graph as Microsoft<br/>Graph API
    participant SP as SharePoint

    Agent->>MCP: McpToolset → list_tools / get_site_content
    MCP->>Meta: GET /identity (audience=api://AzureADTokenExchange)
    Meta-->>MCP: GCP OIDC token
    MCP->>Entra: ClientAssertionCredential(func=gcp_token)
    Entra-->>MCP: Azure access token
    MCP->>Graph: GET /sites/{id}/drive/root:/path:/children
    Graph->>SP: Resolve content (ACL enforced)
    SP-->>Graph: Content
    Graph-->>MCP: JSON response
    MCP-->>Agent: Tool result
```

Let's break down the token exchange step by step.

### Step 1: get a GCP OIDC token

The MCP server runs on Cloud Run with a GCP service account. Every Cloud Run instance has access to the GCP metadata server, which can issue OIDC tokens for the service account:

```python
def _get_gcp_token():
    resp = httpx.get(
        "http://metadata.google.internal"
        "/computeMetadata/v1/instance"
        "/service-accounts/default/identity",
        params={"audience": "api://AzureADTokenExchange"},
        headers={"Metadata-Flavor": "Google"},
    )
    return resp.text
```

The `audience` parameter is crucial -- it must match the audience configured in the Entra ID federated credential. `api://AzureADTokenExchange` is the standard audience for cross-cloud federation.

### Step 2: exchange for an Azure token

The Azure SDK's `ClientAssertionCredential` takes a callable that returns the assertion (the GCP OIDC token). It sends this to Entra ID, which validates the token against the federated credential trust:

```python
credential = ClientAssertionCredential(
    tenant_id=TENANT_ID,
    client_id=CLIENT_ID,
    func=_get_gcp_token,
)
token = credential.get_token("https://graph.microsoft.com/.default")
```

For this to work, the Entra ID app registration must have a **federated credential** configured with:
- **Issuer**: `https://accounts.google.com`
- **Subject**: the GCP service account's unique ID (a numeric ID, not the email)
- **Audiences**: `api://AzureADTokenExchange`

The app must also have the **`Sites.Read.All`** permission (or per-site scoping) on Microsoft Graph.

### Step 3: call Microsoft Graph

With the Azure access token in hand, the MCP server makes standard Graph API calls:

```python
def _graph_headers() -> dict:
    token = _get_azure_token()
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
```

SharePoint ACLs are enforced by Graph API -- the agent can only see sites and files that the Entra ID app registration has access to. You control the blast radius on the Microsoft side.

### The fallback

If the WIF exchange fails (common during local development when there's no metadata server), the code falls back to an `AZURE_ACCESS_TOKEN` environment variable:

```python
except Exception as exc:
    logger.warning(
        "Azure token exchange failed, falling back"
        " to AZURE_ACCESS_TOKEN env var: %s", exc,
    )
    return os.environ.get("AZURE_ACCESS_TOKEN", "")
```

This is a pragmatic choice for development. In production on Cloud Run, the metadata server is always available and the WIF exchange is the only path.

### OpenTelemetry instrumentation

`server.py` calls `configure_otel("sharepoint-mcp-server")` at startup, from `src/connectors/sharepoint/otel_setup.py` (added in branch `021-agent-observability`). This configures an OTLP/gRPC exporter pointed at `telemetry.googleapis.com:443`, using the Cloud Run instance's Application Default Credentials. Every MCP tool call emits an OTel span, which is correlated with the agent-side spans via W3C trace context propagation — so the distributed trace in Agent Observability shows the full path from user prompt through agent reasoning to SharePoint tool call and back. See [Agent observability](../021-agent-observability.md).

## The container image

The Dockerfile is minimal:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
COPY pyproject.toml .
COPY server.py .
RUN uv pip install --system --no-cache -r <(uv export --format requirements-txt --no-hashes)
ENV PORT=8080
CMD ["python", "server.py"]
```

It uses a multi-stage copy to get `uv` from its official image, then installs dependencies from the lockfile. The server starts on port 8080 using FastMCP's streamable HTTP transport:

```python
if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    mcp.run(transport="streamable-http", host="0.0.0.0", port=port)
```

Build and push with:
```bash
gcloud builds submit \
  --tag us-central1-docker.pkg.dev/$PROJECT_ID/ai-agents/mcp-sharepoint:latest \
  src/connectors/sharepoint/
```

After the image is in Artifact Registry, uncomment the Pattern C block in `terraform/environments/dev/main.tf` and run `terraform apply`.

## How agents connect

On the agent side, connecting to an MCP server is straightforward with ADK's `McpToolset`:

```python
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset

tools, exit_stack = await McpToolset.from_server(
    connection_params=StreamableHTTPConnectionParams(url="https://mcp-sharepoint-xxxxx.run.app")
)
```

The `McpToolset` connects to the server, discovers available tools (list_sites, get_site_content, get_file_content), and returns them as ADK-compatible tool objects. The agent's LLM can then invoke them like any other function call.

## Agent Registry registration

Deploying the Cloud Run service makes it reachable, but it is not visible to Agent Registry
until explicitly registered. Agent Runtime agents are auto-registered; Cloud Run MCP servers
are not.

The script `scripts/register_mcp_server.py` registers the server after deploy:

```bash
uv run python scripts/register_mcp_server.py \
  --project-id PROJECT_ID \
  --mcp-server-url "https://mcp-sharepoint-xxxxx-xx.a.run.app" \
  --display-name "AIPatterns MCP Server" \
  --description "Pattern C external MCP server for AIPatterns"
```

This calls `POST https://agentregistry.googleapis.com/v1/projects/{project}/locations/{location}/services` (GA since June 2026; Cloud Run also supports automatic MCP registration via `--functional-type=mcp-server`)
with a `Service` resource containing the endpoint URL and `mcpServerSpec: {type: "NO_SPEC"}`.

In CI, the `register-mcp-server` job in `deploy.yml` runs this automatically after
`deploy-infra`. It only runs when `vars.MCP_SERVER_URL` is set in the environment's GitHub
Actions variables.

### Agent Registry API payload

```json
{
  "displayName": "AIPatterns MCP Server",
  "description": "Pattern C external MCP server for AIPatterns",
  "interfaces": [
    {
      "protocolBinding": "HTTP_JSON",
      "url": "https://mcp-sharepoint-xxxxx-xx.a.run.app"
    }
  ],
  "mcpServerSpec": {
    "type": "NO_SPEC"
  }
}
```

The `NO_SPEC` type registers the endpoint without tool introspection. A future enhancement
can add `TOOL_SPEC` content (the `tools/list` JSON) for richer in-registry discovery.

### Location configuration

The `register-mcp-server` job in `deploy.yml` defaults to `us-central1`,
matching the project's primary GCP region. Override by setting `vars.AGENT_REGISTRY_LOCATION`
in GitHub Actions environment variables to `global` or any single region supported by Agent Registry (manual registration is not supported in `us` or `eu` multi-region locations). Data residency assessment is out of scope for this repository; choose locations according to your organization's risk and architecture requirements.

## Where to go next

You've now seen both deployment patterns -- Pattern B for agents on Agent Runtime, Pattern C for MCP servers on Cloud Run. Next, read [Workflow templates](04-workflow-templates.md) to learn about the ADK workflow patterns (sequential, loop, parallel, multi-agent, MCP) that form the backbone of every archetype. Or jump to [Security architecture](08-security.md) for a deeper look at the WIF trust chain and IAM design.

## Google Cloud references

- [Host MCP servers on Cloud Run](https://cloud.google.com/run/docs/host-mcp-servers) — deployment patterns for streamable HTTP and SSE transport
- [Deploy a remote MCP server tutorial](https://cloud.google.com/run/docs/tutorials/deploy-remote-mcp-server) — step-by-step Cloud Run MCP deployment
- [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation) — federated identity for cross-cloud access
- [ADK MCP tools](https://google.github.io/adk-docs/tools-custom/mcp-tools/) — McpToolset, SseConnectionParams, StdioConnectionParams
