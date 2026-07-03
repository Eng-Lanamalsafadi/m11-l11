"""YOUR tests for the observability layer.

Per the lab guide, write at least 3 substantive tests, each with at least
1 assertion. The autograder enforces only the structure (3+ test functions,
each with an `assert` and a non-stub body); the specific behaviors you
choose to verify are up to you.

You name the tests, you decide what to assert, you choose the test
strategy (TestClient + header inspection? caplog + log parsing?
/metrics scrape + counter delta?). The placeholders below show one
possible split (one test per middleware), but you are free to pick any
three behaviors that exercise meaningful properties of your
instrumentation -- e.g. test that the request-id flows across two
sequential requests with distinct ids, test that the metrics counter
reflects a 500 response status correctly, test that the structured log
line carries the X-Request-ID matching the response header.

The autograder does not import your test function names; rename them
freely.
"""

import pytest
import json
import logging

from fastapi.testclient import TestClient

from api.main import app
from api.observability import requests_total


def test_request_id_header_present():
    client = TestClient(app)
    resp = client.get("/readyz")
    req_id = resp.headers.get("x-request-id")
    assert req_id is not None
    assert len(req_id) >= 8


def test_requests_total_increments(caplog=None):
    client = TestClient(app)
    resp = client.get("/readyz")
    status = str(resp.status_code)
    metrics_text = client.get("/metrics").text
    assert f'requests_total{{path="/readyz",status="{status}"}}' in metrics_text

def test_log_request_id_matches_header(caplog):
    caplog.set_level(logging.INFO, logger="m11.api")
    client = TestClient(app)
    resp = client.get("/readyz")
    header_id = resp.headers.get("x-request-id")

    matched = False
    for record in caplog.records:
        try:
            payload = json.loads(record.getMessage())
        except (json.JSONDecodeError, TypeError):
            continue
        if payload.get("request_id") == header_id:
            matched = True
            break

    assert matched