import urllib.error
from unittest.mock import MagicMock

import pytest
from botocore.credentials import Credentials

from scripts.api_smoke_test import NoRedirectHandler, parse_endpoint, send_request


def test_parse_endpoint_accepts_https_api_base():
    endpoint = "https://example.execute-api.ap-southeast-2.amazonaws.com/"
    assert parse_endpoint(endpoint, "ap-southeast-2") == (
        "https://example.execute-api.ap-southeast-2.amazonaws.com"
    )


@pytest.mark.parametrize(
    "endpoint",
    (
        "http://example.execute-api.ap-southeast-2.amazonaws.com",
        "https://example.execute-api.ap-southeast-2.amazonaws.com/prod",
        "https://user:password@example.execute-api.ap-southeast-2.amazonaws.com",
        "https://attacker.example",
        "https://example.execute-api.us-east-1.amazonaws.com",
    ),
)
def test_parse_endpoint_rejects_non_api_base_urls(endpoint):
    with pytest.raises(ValueError):
        parse_endpoint(endpoint, "ap-southeast-2")


def test_send_request_signs_with_execute_api_service(monkeypatch):
    response = MagicMock()
    response.status = 200
    response.read.return_value = b"{}"
    response.__enter__.return_value = response
    opener = MagicMock()
    opener.open.return_value = response
    monkeypatch.setattr("urllib.request.build_opener", MagicMock(return_value=opener))

    result = send_request(
        "GET",
        "https://example.execute-api.ap-southeast-2.amazonaws.com/health",
        "ap-southeast-2",
        credentials=Credentials("test-access-key", "test-secret-key"),
    )

    assert result == (200, b"{}")
    request = opener.open.call_args.args[0]
    assert request.get_header("Authorization").startswith("AWS4-HMAC-SHA256 ")


def test_send_request_returns_http_error_status(monkeypatch):
    error = urllib.error.HTTPError(
        "https://example.execute-api.ap-southeast-2.amazonaws.com/health",
        403,
        "Forbidden",
        {},
        None,
    )
    opener = MagicMock()
    opener.open.side_effect = error
    monkeypatch.setattr("urllib.request.build_opener", MagicMock(return_value=opener))

    result = send_request(
        "GET",
        "https://example.execute-api.ap-southeast-2.amazonaws.com/health",
        "ap-southeast-2",
    )

    assert result == (403, b"")


def test_redirect_handler_does_not_forward_signed_requests():
    assert NoRedirectHandler().redirect_request(None, None, 302, "", {}, "https://attacker.example") is None
