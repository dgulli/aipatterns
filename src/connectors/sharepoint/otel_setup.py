"""OTel setup for the SharePoint MCP server.

Configures an OTLP/gRPC span exporter targeting the GCP Telemetry API,
enabling distributed traces from agent requests through MCP tool spans.

Authentication uses google-auth's AuthMetadataPlugin so that access tokens
are refreshed automatically on each gRPC call — avoiding the ~1-hour token
expiry that would occur with a static Bearer header.
"""

import logging

import google.auth
import google.auth.exceptions
import google.auth.transport.grpc as google_auth_grpc
import google.auth.transport.requests
import grpc
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_TELEMETRY_ENDPOINT = "telemetry.googleapis.com:443"
_logger = logging.getLogger(__name__)


def configure_otel(service_name: str) -> None:
    """Configure OTel OTLP export to the GCP Telemetry API.

    Uses AuthMetadataPlugin so credentials are refreshed per-RPC, preventing
    token expiry for long-running servers.

    No-op (logs warning) when ADC credentials are unavailable or cannot be
    refreshed.
    """
    try:
        credentials, _ = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
    except google.auth.exceptions.GoogleAuthError as exc:
        _logger.warning(
            "OTel setup skipped — credentials unavailable (service: %s): %s",
            service_name,
            exc,
        )
        return

    request = google.auth.transport.requests.Request()
    auth_plugin = google_auth_grpc.AuthMetadataPlugin(credentials, request)
    channel_credentials = grpc.composite_channel_credentials(
        grpc.ssl_channel_credentials(),
        grpc.metadata_call_credentials(auth_plugin),
    )
    exporter = OTLPSpanExporter(
        endpoint=_TELEMETRY_ENDPOINT,
        credentials=channel_credentials,
    )
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
