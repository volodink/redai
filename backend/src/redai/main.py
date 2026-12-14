from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Literal

import psycopg
import redis
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from redai.access_admin import migrate_access
from redai.access_admin_http import access_router
from redai.application import foundation_info
from redai.auth import DevGate
from redai.identity import migrate
from redai.identity_http import identity_router
from redai.settings import Settings
from redai.user_admin import migrate_admin
from redai.user_admin_http import admin_router


class Status(BaseModel):
    status: Literal["ok", "not_ready"]


class Info(BaseModel):
    name: str
    stage: Literal["foundation"]
    product_data_available: bool


class DevMCPGate:
    """Authenticate every MCP transport request, not just tool calls."""

    def __init__(self, app: ASGIApp, gate: DevGate) -> None:
        self.app = app
        self.gate = gate

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = scope.get("headers", [])
            credentials = [v.decode("latin-1") for k, v in headers if k == b"authorization"]
            if len(credentials) != 1 or not self.gate.permits(credentials[0]):
                result = JSONResponse(
                    {"detail": "Unauthorized"},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
                await result(scope, receive, send)
                return
        await self.app(scope, receive, send)


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_env()
    server = FastMCP(
        "RedAI Foundation",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=["localhost:*", "127.0.0.1:*", "testserver"],
            allowed_origins=["http://localhost:*", "http://127.0.0.1:*"],
        ),
    )

    @server.tool()
    def get_foundation_info() -> dict[str, object]:
        """Return non-sensitive foundation metadata. No product data is available."""
        return asdict(foundation_info())

    transport = server.streamable_http_app()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if config.identity_origin:
            if not config.database_url:
                raise RuntimeError("Identity requires a database")
            migrate(config.database_url)
            migrate_admin(config.database_url)
            migrate_access(config.database_url)
        async with server.session_manager.run():
            yield

    app = FastAPI(title="RedAI", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, __: RequestValidationError) -> JSONResponse:
        # Never reflect malformed credential input in validation responses.
        return JSONResponse(
            {"detail": "Invalid request"}, status_code=422,
            headers={"Cache-Control": "no-store"},
        )

    app.include_router(identity_router(config.database_url, config.identity_origin))
    app.include_router(admin_router(config.database_url, config.identity_origin))
    app.include_router(access_router(config.database_url, config.identity_origin))

    @app.get("/api/v1/health/live", response_model=Status)
    def live() -> Status:
        return Status(status="ok")

    @app.get("/api/v1/health/ready", response_model=Status)
    def ready(response: Response) -> Status:
        if config.database_url and config.redis_url:
            try:
                with psycopg.connect(config.database_url, connect_timeout=3) as conn:
                    conn.execute("SELECT 1")
                with redis.Redis.from_url(
                    config.redis_url, socket_connect_timeout=3, socket_timeout=3
                ) as client:
                    client.ping()
                return Status(status="ok")
            except (psycopg.Error, redis.RedisError, ValueError):
                pass
        response.status_code = 503
        return Status(status="not_ready")

    @app.get("/api/v1/foundation", response_model=Info)
    def info(request: Request) -> Info | JSONResponse:
        credentials = request.headers.getlist("authorization")
        if len(credentials) != 1 or not config.gate.permits(credentials[0]):
            return JSONResponse(
                {"detail": "Unauthorized"}, status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
        return Info(**asdict(foundation_info()))

    app.mount("/", DevMCPGate(transport, config.gate))
    return app


app = create_app()
