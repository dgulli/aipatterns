"""Contract test: Model Armor sanitize API structure validation.

Validates that our Model Armor integration code produces correctly
structured requests. Does NOT call the live API.
"""


def build_sanitize_prompt_request(
    project_id: str,
    location_id: str,
    template_id: str,
    prompt_text: str,
) -> dict:
    """Build a Model Armor SanitizeUserPrompt request."""
    return {
        "name": (
            f"projects/{project_id}/locations/{location_id}/templates/{template_id}"
        ),
        "user_prompt_data": {"text": prompt_text},
    }


def build_sanitize_response_request(
    project_id: str,
    location_id: str,
    template_id: str,
    response_text: str,
) -> dict:
    """Build a Model Armor SanitizeModelResponse request."""
    return {
        "name": (
            f"projects/{project_id}/locations/{location_id}/templates/{template_id}"
        ),
        "model_response_data": {"text": response_text},
    }


def parse_sanitization_result(response: dict) -> dict:
    """Parse a sanitization response into a summary."""
    result = response.get("sanitizationResult", {})
    return {
        "matched": (result.get("filterMatchState") == "MATCH_FOUND"),
        "filters": list(result.get("filterResults", {}).keys()),
        "success": result.get("invocationResult") == "SUCCESS",
    }


class TestSanitizePromptRequest:
    def test_request_has_template_path(self):
        req = build_sanitize_prompt_request(
            "proj",
            "australia-southeast1",
            "tmpl1",
            "hello",
        )
        assert "proj" in req["name"]
        assert "australia-southeast1" in req["name"]
        assert "tmpl1" in req["name"]

    def test_request_has_prompt_text(self):
        req = build_sanitize_prompt_request(
            "proj",
            "loc",
            "tmpl",
            "test prompt",
        )
        assert req["user_prompt_data"]["text"] == "test prompt"


class TestSanitizeResponseRequest:
    def test_request_has_response_text(self):
        req = build_sanitize_response_request(
            "proj",
            "loc",
            "tmpl",
            "model output",
        )
        assert req["model_response_data"]["text"] == "model output"


class TestParseSanitizationResult:
    def test_match_found(self):
        response = {
            "sanitizationResult": {
                "filterMatchState": "MATCH_FOUND",
                "filterResults": {
                    "rai": {},
                    "pi_and_jailbreak": {},
                },
                "invocationResult": "SUCCESS",
            }
        }
        parsed = parse_sanitization_result(response)
        assert parsed["matched"] is True
        assert "rai" in parsed["filters"]
        assert parsed["success"] is True

    def test_no_match(self):
        response = {
            "sanitizationResult": {
                "filterMatchState": "NO_MATCH_FOUND",
                "filterResults": {},
                "invocationResult": "SUCCESS",
            }
        }
        parsed = parse_sanitization_result(response)
        assert parsed["matched"] is False
        assert parsed["success"] is True

    def test_empty_response(self):
        parsed = parse_sanitization_result({})
        assert parsed["matched"] is False
        assert parsed["success"] is False
