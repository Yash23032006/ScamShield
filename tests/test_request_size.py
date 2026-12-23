import asyncio

import pytest

from backend.core.request_size import RequestBodyLimitMiddleware


def run_asgi(app, scope, messages):
    sent = []
    queue = list(messages)

    async def receive():
        if queue:
            return queue.pop(0)
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    return sent


def make_scope(headers=None):
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "method": "POST",
        "path": "/test",
        "headers": headers or [],
    }


async def echo_app(scope, receive, send):
    while True:
        message = await receive()

        if message["type"] == "http.disconnect":
            return

        if not message.get("more_body", False):
            break

    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": []
    })
    await send({
        "type": "http.response.body",
        "body": b"OK"
    })


def test_rejects_content_length_over_limit():
    middleware = RequestBodyLimitMiddleware(echo_app, max_body_size=10)

    sent = run_asgi(
        middleware,
        make_scope([(b"content-length", b"11")]),
        []
    )

    assert sent[0]["status"] == 413


def test_rejects_chunked_body_over_limit():
    middleware = RequestBodyLimitMiddleware(echo_app, max_body_size=10)

    sent = run_asgi(
        middleware,
        make_scope(),
        [
            {
                "type": "http.request",
                "body": b"123456",
                "more_body": True
            },
            {
                "type": "http.request",
                "body": b"78901",
                "more_body": False
            }
        ]
    )

    assert sent[0]["status"] == 413


def test_accepts_body_within_limit():
    middleware = RequestBodyLimitMiddleware(echo_app, max_body_size=10)

    sent = run_asgi(
        middleware,
        make_scope(),
        [
            {
                "type": "http.request",
                "body": b"12345",
                "more_body": False
            }
        ]
    )

    assert sent[0]["status"] == 200
