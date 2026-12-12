"""The web app compresses responses and lets browsers keep build assets."""

import re
from pathlib import Path

import pytest

pytest.importorskip("fastapi", reason="web dependency not installed")

from fastapi.testclient import TestClient  # noqa: E402

from PQEnalyzer.web.app import create_app  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"


def _first_asset(client, suffix):
    page = client.get("/", headers={"Accept-Encoding": "gzip"})
    assert page.status_code == 200
    assert page.headers["cache-control"] == "no-cache"
    names = re.findall(r'(?:src|href)="(/assets/[^"]+\.' + suffix + r')"', page.text)
    assert names
    return names[0]


def _check_delivery(client, api_path):
    script = _first_asset(client, "js")
    plain = client.get(script, headers={"Accept-Encoding": "identity"})
    packed = client.get(script, headers={"Accept-Encoding": "gzip"})

    assert packed.headers["content-encoding"] == "gzip"
    assert packed.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert packed.content == plain.content
    with client.stream("GET", script, headers={"Accept-Encoding": "gzip"}) as raw:
        sent = b"".join(raw.iter_raw())
    assert len(sent) * 2 < len(plain.content)
    api = client.get(api_path, headers={"Accept-Encoding": "gzip"})
    assert "immutable" not in api.headers.get("cache-control", "")


def test_assets_are_compressed_and_cached():
    with TestClient(create_app([str(DATA / "md-01.en")], "auto")) as client:
        _check_delivery(client, "/api/meta")
        assert client.get("/api/meta").headers["cache-control"] == "no-store"


def test_large_api_responses_are_compressed():
    with TestClient(create_app([str(DATA / "md-01.en")], "auto")) as client:
        response = client.get("/api/summaries", headers={"Accept-Encoding": "gzip"})
        assert response.status_code == 200
        if len(response.content) >= 1000:
            assert response.headers["content-encoding"] == "gzip"


def test_event_stream_is_never_compressed():
    from PQEnalyzer.web.delivery import FastDelivery

    sent = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"content-type", b"text/event-stream")]})
        await send({"type": "http.response.body", "body": b"x" * 5000,
                    "more_body": False})

    async def send(message):
        sent.append(message)

    import asyncio
    scope = {"type": "http", "path": "/api/events", "method": "GET",
             "headers": [(b"accept", b"text/event-stream"),
                         (b"accept-encoding", b"gzip")]}
    asyncio.run(FastDelivery(app)(scope, None, send))
    headers = dict(sent[0]["headers"])
    assert b"content-encoding" not in headers
    assert sent[1]["body"] == b"x" * 5000
