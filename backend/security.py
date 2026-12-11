"""
AI Health Guardian v4.0
Centralized Backend Security

Features:
- Trusted host validation
- Early request-size checks
- Security response headers
- Restricted browser permissions
- Sensitive response cache prevention
- Shared PDF validation

Important:
Request-size middleware is an early check only.
Actual upload limits must also be enforced
inside each document-processing endpoint.
"""

import os
import pymupdf

from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    UploadFile,
)

from fastapi.responses import JSONResponse

from starlette.middleware.trustedhost import (
    TrustedHostMiddleware
)


MAX_REQUEST_BYTES = int(
    os.getenv(
        "HEALTH_GUARDIAN_MAX_REQUEST_BYTES",
        str(15 * 1024 * 1024)
    )
)

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 100


def configure_security(app: FastAPI) -> None:
    """
    Configure centralized application security.
    Call this once from server.py.
    """

    allowed_hosts = [
        host.strip()
        for host in os.getenv(
            "HEALTH_GUARDIAN_ALLOWED_HOSTS",
            "localhost,127.0.0.1"
        ).split(",")
        if host.strip()
    ]

    if not allowed_hosts:
        raise RuntimeError(
            "At least one trusted host is required."
        )

    if MAX_REQUEST_BYTES <= 0:
        raise RuntimeError(
            "Request size limit must be positive."
        )

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=allowed_hosts
    )

    @app.middleware("http")
    async def security_middleware(
        request: Request,
        call_next
    ):

        content_length = request.headers.get(
            "content-length"
        )

        response = None

        if content_length is not None:

            try:
                size = int(content_length)

                if size < 0:
                    response = JSONResponse(
                        {"detail": "Invalid request size."},
                        status_code=400
                    )

                elif size > MAX_REQUEST_BYTES:
                    response = JSONResponse(
                        {"detail": "Request too large."},
                        status_code=413
                    )

            except ValueError:
                response = JSONResponse(
                    {"detail": "Invalid Content-Length."},
                    status_code=400
                )

        if response is None:
            response = await call_next(request)

        response.headers[
            "X-Content-Type-Options"
        ] = "nosniff"

        response.headers[
            "X-Frame-Options"
        ] = "DENY"

        response.headers[
            "Referrer-Policy"
        ] = "no-referrer"

        response.headers[
            "Permissions-Policy"
        ] = (
            "camera=(), "
            "microphone=(), "
            "geolocation=()"
        )

        response.headers[
            "Cache-Control"
        ] = "no-store"

        return response


async def validate_uploaded_pdf(
    file: UploadFile
) -> bytes:
    """
    Validate an uploaded PDF and return its bytes.

    Intended for reuse by document endpoints.
    """

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    try:
        content = await file.read(
            MAX_PDF_BYTES + 1
        )

        if len(content) > MAX_PDF_BYTES:
            raise HTTPException(
                status_code=413,
                detail="PDF must not exceed 10 MB."
            )

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF signature."
            )

        try:
            with pymupdf.open(
                stream=content,
                filetype="pdf"
            ) as document:

                if document.needs_pass:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "Password-protected PDFs "
                            "are not supported."
                        )
                    )

                if document.page_count > MAX_PDF_PAGES:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "PDF must not exceed "
                            "100 pages."
                        )
                    )

        except HTTPException:
            raise

        except Exception as error:
            raise HTTPException(
                status_code=400,
                detail="Unable to process PDF."
            ) from error

        return content

    finally:
        await file.close()



class RequestBodyLimitMiddleware:
    """
    Limit actual HTTP request-body size.

    Standard requests: 15 MB
    Combined PDF uploads: 32 MB

    This middleware buffers accepted requests.
    """

    DEFAULT_LIMIT = 15 * 1024 * 1024
    MULTI_FILE_LIMIT = 32 * 1024 * 1024

    MULTI_FILE_PATHS = {
        "/combined-claim/analyze",
        "/policy-comparison/compare-pdfs",
    }

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        import json

        path = scope.get("path", "")

        limit = (
            self.MULTI_FILE_LIMIT
            if path in self.MULTI_FILE_PATHS
            else self.DEFAULT_LIMIT
        )

        async def reject(status, detail):
            body = json.dumps(
                {"detail": detail}
            ).encode("utf-8")

            await send({
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                    (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff"),
                ],
            })

            await send({
                "type": "http.response.body",
                "body": body,
            })

        headers = dict(scope.get("headers", []))
        declared = headers.get(b"content-length")

        if declared is not None:
            try:
                declared_size = int(declared)
            except ValueError:
                await reject(400, "Invalid Content-Length")
                return

            if declared_size < 0:
                await reject(400, "Invalid Content-Length")
                return

            if declared_size > limit:
                await reject(413, "Request too large")
                return

        chunks = []
        total = 0

        while True:
            message = await receive()

            if message["type"] == "http.disconnect":
                return

            if message["type"] != "http.request":
                continue

            chunk = message.get("body", b"")
            total += len(chunk)

            if total > limit:
                await reject(413, "Request too large")
                return

            chunks.append(chunk)

            if not message.get("more_body", False):
                break

        body = b"".join(chunks)
        delivered = False

        async def replay_receive():
            nonlocal delivered

            if not delivered:
                delivered = True

                return {
                    "type": "http.request",
                    "body": body,
                    "more_body": False,
                }

            return await receive()

        await self.app(
            scope,
            replay_receive,
            send,
        )



# ============================================================
# CENTRALIZED API RATE LIMITING
# ============================================================

import json
import math
import time

from collections import defaultdict, deque
from threading import Lock


class RateLimitMiddleware:
    """
    Per-client sliding-window API rate limiter.

    Intended for local development and a single
    application process.

    Uses the ASGI client address rather than
    trusting user-supplied forwarding headers.
    """

    WINDOW_SECONDS = 60

    MAX_CLIENTS = 10000

    PDF_PATHS = {
        "/upload-policy",
        "/analyze-policy",
        "/ask-policy",
        "/hospital-bill/analyze",
        "/claim/analyze",
        "/combined-claim/analyze",
        "/policy-comparison/compare-pdfs",
    }

    EXEMPT_PATHS = {
        "/health",
        "/insurance-chatbot/health",
    }

    def __init__(self, app):
        self.app = app
        self.requests = defaultdict(deque)
        self.lock = Lock()

    def get_limit(self, method, path):

        if method == "GET":
            return 120

        if path == "/insurance-chatbot/chat":
            return 30

        if path in self.PDF_PATHS:
            return 20

        return 30

    def check_limit(self, client, method, path):

        now = time.monotonic()
        limit = self.get_limit(method, path)

        key = (
            client,
            "GET" if method == "GET"
            else "PDF" if path in self.PDF_PATHS
            else "CHAT" if path == "/insurance-chatbot/chat"
            else "OTHER"
        )

        with self.lock:

            # Periodically remove expired client entries.
            if len(self.requests) > self.MAX_CLIENTS:

                expired_keys = []

                for existing_key, timestamps in self.requests.items():

                    while (
                        timestamps
                        and now - timestamps[0] >= self.WINDOW_SECONDS
                    ):
                        timestamps.popleft()

                    if not timestamps:
                        expired_keys.append(existing_key)

                for expired_key in expired_keys:
                    del self.requests[expired_key]

            timestamps = self.requests[key]

            while (
                timestamps
                and now - timestamps[0] >= self.WINDOW_SECONDS
            ):
                timestamps.popleft()

            if len(timestamps) >= limit:

                retry_after = max(
                    1,
                    math.ceil(
                        self.WINDOW_SECONDS
                        - (now - timestamps[0])
                    )
                )

                return False, retry_after

            timestamps.append(now)

            return True, 0

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "GET").upper()
        path = scope.get("path", "")

        if (
            method == "OPTIONS"
            or path in self.EXEMPT_PATHS
        ):
            await self.app(scope, receive, send)
            return

        client_info = scope.get("client")

        client = (
            client_info[0]
            if client_info
            else "unknown"
        )

        allowed, retry_after = self.check_limit(
            client,
            method,
            path
        )

        if not allowed:

            body = json.dumps({
                "detail": (
                    "Too many requests. "
                    "Please try again later."
                )
            }).encode("utf-8")

            headers = [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
                (b"retry-after", str(retry_after).encode()),
                (b"cache-control", b"no-store"),
                (b"x-content-type-options", b"nosniff"),
            ]

            await send({
                "type": "http.response.start",
                "status": 429,
                "headers": headers,
            })

            await send({
                "type": "http.response.body",
                "body": body,
            })

            return

        await self.app(scope, receive, send)
