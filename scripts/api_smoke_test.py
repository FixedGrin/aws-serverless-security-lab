"""Opt-in smoke test for the deployed IAM-protected HTTP API."""
import argparse
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from uuid import uuid4

import botocore.session
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, new_url):
        return None


def parse_endpoint(value, region):
    endpoint = urllib.parse.urlsplit(value)
    hostname = endpoint.hostname or ""
    aws_suffixes = (
        f".execute-api.{region}.amazonaws.com",
        f".execute-api.{region}.amazonaws.com.cn",
    )
    if (
        endpoint.scheme != "https"
        or not endpoint.netloc
        or endpoint.netloc.lower() != hostname
        or endpoint.path not in ("", "/")
        or endpoint.query
        or endpoint.fragment
        or endpoint.username
        or endpoint.password
        or not any(
            hostname.endswith(suffix) and len(hostname) > len(suffix)
            for suffix in aws_suffixes
        )
    ):
        raise ValueError("endpoint must be this region's HTTPS API Gateway base URL without a path or query")
    return value.rstrip("/")


def send_request(method, url, region, credentials=None, body=None):
    headers = {"content-type": "application/json"} if body is not None else {}
    request = AWSRequest(method=method, url=url, data=body, headers=headers)
    if credentials is not None:
        SigV4Auth(credentials, "execute-api", region).add_auth(request)

    prepared = request.prepare()
    http_request = urllib.request.Request(
        prepared.url,
        data=prepared.body,
        headers=dict(prepared.headers),
        method=method,
    )
    try:
        opener = urllib.request.build_opener(NoRedirectHandler())
        with opener.open(http_request, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def expect_status(label, result, expected):
    status, _ = result
    if status != expected:
        raise RuntimeError(f"{label}: expected HTTP {expected}, received HTTP {status}")
    print(f"PASS {label}: HTTP {status}")


def run(endpoint, region, profile=None):
    if profile:
        os.environ["AWS_PROFILE"] = profile
    session = botocore.session.get_session()
    credentials = session.get_credentials()
    if credentials is None:
        raise RuntimeError("No AWS credentials found in the Botocore credential chain")
    credentials = credentials.get_frozen_credentials()

    unsigned_routes = (
        ("GET", "/health", None, "unsigned GET /health"),
        ("POST", "/items", json.dumps({"name": "unsigned"}).encode(), "unsigned POST /items"),
        ("GET", "/items/smoke-test", None, "unsigned GET /items/{id}"),
    )
    for method, path, body, label in unsigned_routes:
        expect_status(
            label,
            send_request(method, endpoint + path, region, body=body),
            403,
        )

    expect_status(
        "signed GET /health",
        send_request("GET", endpoint + "/health", region, credentials=credentials),
        200,
    )

    name = f"smoke-test-{uuid4()}"
    create_result = send_request(
        "POST",
        endpoint + "/items",
        region,
        credentials=credentials,
        body=json.dumps({"name": name}).encode(),
    )
    expect_status("signed POST /items", create_result, 201)
    item = json.loads(create_result[1])
    item_id = item.get("id")
    if not isinstance(item_id, str) or item.get("name") != name:
        raise RuntimeError("signed POST /items returned an unexpected item")

    item_path = "/items/" + urllib.parse.quote(item_id, safe="")
    get_result = send_request(
        "GET",
        endpoint + item_path,
        region,
        credentials=credentials,
    )
    expect_status("signed GET /items/{id}", get_result, 200)
    retrieved = json.loads(get_result[1])
    if retrieved.get("id") != item_id or retrieved.get("name") != name:
        raise RuntimeError("signed GET /items/{id} did not return the created item")
    print("PASS created item was retrieved successfully")
    print("NOTE one DynamoDB item was created and is not deleted by this test")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True, help="Terraform api_base_url output")
    parser.add_argument("--region", required=True, help="AWS region for SigV4 signing")
    parser.add_argument("--profile", help="AWS CLI profile; defaults to the standard credential chain")
    args = parser.parse_args()
    run(parse_endpoint(args.endpoint, args.region), args.region, args.profile)


if __name__ == "__main__":
    main()
