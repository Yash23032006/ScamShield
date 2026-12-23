class RequestBodyTooLarge(Exception):
    """Raised when an incoming request exceeds the configured body limit."""


class RequestBodyLimitMiddleware:
    """Limit incoming HTTP request bodies without buffering them."""

    def __init__(self, app, max_body_size: int = 6 * 1024 * 1024):
        self.app = app
        self.max_body_size = max_body_size

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length = None

        for name, value in scope.get("headers", []):
            if name.lower() == b"content-length":
                try:
                    content_length = int(value)
                except ValueError:
                    content_length = None
                break

        if content_length is not None and content_length > self.max_body_size:
            await self._send_error(send)
            return

        received_bytes = 0
        response_started = False

        async def tracked_send(message):
            nonlocal response_started

            if message["type"] == "http.response.start":
                response_started = True

            await send(message)

        async def limited_receive():
            nonlocal received_bytes

            message = await receive()

            if message["type"] == "http.request":
                received_bytes += len(message.get("body", b""))

                if received_bytes > self.max_body_size:
                    raise RequestBodyTooLarge()

            return message

        try:
            await self.app(scope, limited_receive, tracked_send)
        except RequestBodyTooLarge:
            if not response_started:
                await self._send_error(send)

    async def _send_error(self, send):
        body = b'{"detail":"Request body exceeds the 6 MB limit."}'

        await send({
            "type": "http.response.start",
            "status": 413,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode())
            ]
        })

        await send({
            "type": "http.response.body",
            "body": body
        })
