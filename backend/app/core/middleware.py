"""HTTP hardening middleware (plain ASGI, so request bodies are streamed).

* RequestContextMiddleware -- X-Request-ID + one access-log line per request
  (method, path without query string, status, duration). Never logs bodies,
  query strings, cookies or headers.
* SecurityHeadersMiddleware -- standard security headers on every response.
* BodySizeLimitMiddleware -- 413 for bodies over the configured limits, with
  or without a Content-Length header.
"""
import json
import re
import time
import uuid

from starlette.datastructures import MutableHeaders

from app.core.logger import logger

_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")

API_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cache-Control": "no-store",
}
# JSON API responses never need to load anything.
API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")


class RequestContextMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        incoming = dict(scope.get("headers") or {}).get(b"x-request-id", b"").decode("latin-1")
        request_id = incoming if _REQUEST_ID.match(incoming) else uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        start = time.perf_counter()
        status = {"code": 500}

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            logger.info(
                "request | id=%s %s %s -> %s in %.0fms",
                request_id,
                scope.get("method"),
                scope.get("path"),
                status["code"],
                (time.perf_counter() - start) * 1000,
            )


class SecurityHeadersMiddleware:
    def __init__(self, app, hsts: bool = False):
        self.app = app
        self.hsts = hsts

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        is_docs = scope.get("path", "").startswith(DOCS_PATHS)

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in API_SECURITY_HEADERS.items():
                    if name not in headers:
                        headers[name] = value
                if not is_docs and "Content-Security-Policy" not in headers:
                    headers["Content-Security-Policy"] = API_CSP
                if self.hsts:
                    headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            await send(message)

        await self.app(scope, receive, send_wrapper)


class _BodyTooLarge(Exception):
    pass


class BodySizeLimitMiddleware:
    """413 when a request body exceeds ``max_bytes`` (``max_json_bytes`` for
    JSON). Checks Content-Length first, then counts streamed bytes."""

    def __init__(self, app, max_bytes: int, max_json_bytes: int):
        self.app = app
        self.max_bytes = max_bytes
        self.max_json_bytes = max_json_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers = dict(scope.get("headers") or {})
        content_type = headers.get(b"content-type", b"").decode("latin-1").lower()
        limit = self.max_json_bytes if content_type.startswith("application/json") else self.max_bytes

        length = headers.get(b"content-length")
        if length is not None:
            try:
                if int(length) > limit:
                    return await self._reject(send, limit)
            except ValueError:
                return await self._reject(send, limit, status=400, detail="Invalid Content-Length.")

        received = 0
        response_started = False

        async def counting_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise _BodyTooLarge()
            return message

        async def tracking_send(message):
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, counting_receive, tracking_send)
        except _BodyTooLarge:
            if not response_started:
                await self._reject(send, limit)

    @staticmethod
    async def _reject(send, limit: int, status: int = 413, detail: str | None = None):
        body = json.dumps(
            {"detail": detail or f"Request body too large (limit {limit // 1024} KB)."}
        ).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": body})
