"""Compress responses and let browsers keep build assets."""

import re

from starlette.middleware.gzip import GZipMiddleware

HASHED_ASSET = re.compile(r"/assets/[^/]+-[A-Za-z0-9_-]{8,}\.[a-z0-9]+$")
IMMUTABLE = b"public, max-age=31536000, immutable"
REVALIDATE = b"no-cache"


class FastDelivery:
    """
    Gzip responses and set cache headers for the built frontend.

    Hashed files under ``/assets/`` never change, so browsers keep them for a
    year. Other static pages revalidate. API cache headers are left alone, and
    event streams are not compressed so live updates arrive at once.
    """

    def __init__(self, app, minimum_size=1000):
        self.app = app
        self.gzip = GZipMiddleware(app, minimum_size=minimum_size)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        cache = None
        if HASHED_ASSET.search(path):
            cache = IMMUTABLE
        elif "/api/" not in path:
            cache = REVALIDATE

        async def send_with_cache(message):
            if (cache is not None and message["type"] == "http.response.start"
                    and message["status"] in (200, 304)):
                headers = [(key, value) for key, value in message.get("headers", [])
                           if key.lower() != b"cache-control"]
                headers.append((b"cache-control", cache))
                message = {**message, "headers": headers}
            await send(message)

        accept = dict(scope.get("headers", [])).get(b"accept", b"")
        if b"text/event-stream" in accept:
            await self.app(scope, receive, send_with_cache)
        else:
            await self.gzip(scope, receive, send_with_cache)
