"""Contract tests for src/connectors/sharepoint/otel_setup.py.

Validates that configure_otel() sets up an OTLP exporter targeting the
Telemetry API with per-RPC credential refresh and degrades gracefully when
ADC is unavailable.
No live GCP credentials required.
"""

from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture()
def mock_adc():
    credentials = MagicMock()
    credentials.token = "fake-token"
    with patch(
        "src.connectors.sharepoint.otel_setup.google.auth.default",
        return_value=(credentials, "test-project"),
    ) as m:
        yield m, credentials


def test_configure_otel_sets_tracer_provider(mock_adc):
    mock_default, mock_credentials = mock_adc

    with (
        patch(
            "src.connectors.sharepoint.otel_setup.OTLPSpanExporter"
        ) as mock_exporter_cls,
        patch("src.connectors.sharepoint.otel_setup.trace") as mock_trace,
        patch("src.connectors.sharepoint.otel_setup.grpc"),
        patch(
            "src.connectors.sharepoint.otel_setup.google_auth_grpc"
        ) as mock_auth_grpc,
    ):
        from src.connectors.sharepoint.otel_setup import configure_otel

        configure_otel("test-service")

    mock_exporter_cls.assert_called_once()
    call_kwargs = mock_exporter_cls.call_args.kwargs
    assert call_kwargs["endpoint"] == "telemetry.googleapis.com:443"
    # Must use gRPC channel credentials (auto-refresh), not static Authorization header
    assert "credentials" in call_kwargs
    assert "headers" not in call_kwargs
    mock_trace.set_tracer_provider.assert_called_once()
    # AuthMetadataPlugin must be constructed for per-RPC token refresh
    mock_auth_grpc.AuthMetadataPlugin.assert_called_once()


def test_configure_otel_is_noop_without_adc():
    import google.auth.exceptions

    with (
        patch(
            "src.connectors.sharepoint.otel_setup.google.auth.default",
            side_effect=google.auth.exceptions.DefaultCredentialsError("no ADC"),
        ),
        patch(
            "src.connectors.sharepoint.otel_setup.OTLPSpanExporter"
        ) as mock_exporter_cls,
    ):
        from src.connectors.sharepoint.otel_setup import configure_otel

        configure_otel("test-service")

    mock_exporter_cls.assert_not_called()


def test_configure_otel_is_noop_on_refresh_error():
    """RefreshError (subclass of GoogleAuthError) must also degrade gracefully.

    credentials.refresh() inside AuthMetadataPlugin could raise RefreshError at
    the first Export() call, but GoogleAuthError raised from google.auth.default()
    itself (e.g., invalid JSON key file) should also be silenced.
    """
    import google.auth.exceptions

    with (
        patch(
            "src.connectors.sharepoint.otel_setup.google.auth.default",
            side_effect=google.auth.exceptions.RefreshError("token refresh failed"),
        ),
        patch(
            "src.connectors.sharepoint.otel_setup.OTLPSpanExporter"
        ) as mock_exporter_cls,
    ):
        from src.connectors.sharepoint.otel_setup import configure_otel

        configure_otel("test-service")

    mock_exporter_cls.assert_not_called()
