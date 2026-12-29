"""Tests for src.agent_registration.auth."""

from src.agent_registration.auth import build_registration_url


class TestBuildRegistrationUrl:
    """Tests for build_registration_url."""

    def test_global_endpoint(self):
        url = build_registration_url(
            project_id="my-project",
            app_id="my-app",
        )
        assert url.startswith("https://global-discoveryengine.googleapis.com")
        assert "/projects/my-project/" in url
        assert "/engines/my-app/" in url
        assert url.endswith("/agents")

    def test_us_endpoint(self):
        url = build_registration_url(
            project_id="proj",
            app_id="app",
            endpoint_location="us",
        )
        assert url.startswith("https://us-discoveryengine.googleapis.com")
        assert "/projects/proj/" in url
        assert "/engines/app/" in url

    def test_eu_endpoint(self):
        url = build_registration_url(
            project_id="proj",
            app_id="app",
            endpoint_location="eu",
        )
        assert url.startswith("https://eu-discoveryengine.googleapis.com")

    def test_url_contains_required_path_segments(self):
        url = build_registration_url(
            project_id="p",
            app_id="a",
        )
        assert "/locations/global/" in url
        assert "/collections/default_collection/" in url
        assert "/assistants/default_assistant/" in url
