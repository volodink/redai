"""REST adapter for local identity. Browser mutations require exact Origin."""
from dataclasses import asdict
from uuid import UUID

import psycopg
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr

from redai.identity import SESSION_SECONDS, IdentityService, LoginThrottled, User

COOKIE = "__Host-redai-session"
NO_STORE = {"Cache-Control": "no-store"}


class LoginInput(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: SecretStr = Field(min_length=1, max_length=256)


class UserView(BaseModel):
    id: UUID
    email: str
    display_name: str
    is_admin: bool

    @classmethod
    def from_user(cls, user: User) -> "UserView":
        return cls(**asdict(user))


def identity_router(database_url: str, origin: str) -> APIRouter:
    router = APIRouter(prefix="/api/v1/auth", tags=["local identity"])
    service = IdentityService(database_url)

    def enabled() -> None:
        if not database_url or not origin:
            raise HTTPException(503, "Identity unavailable", headers=NO_STORE)

    def mutation(request: Request) -> None:
        enabled()
        if request.headers.getlist("origin") != [origin]:
            raise HTTPException(403, "Origin denied", headers=NO_STORE)

    @router.post("/login", response_model=UserView)
    def login(payload: LoginInput, request: Request, response: Response) -> UserView:
        mutation(request)
        try:
            result = service.login(payload.email, payload.password.get_secret_value())
        except LoginThrottled:
            raise HTTPException(
                429, "Try again later", headers={**NO_STORE, "Retry-After": "60"}
            ) from None
        except psycopg.Error:
            raise HTTPException(503, "Identity unavailable", headers=NO_STORE) from None
        if result is None:
            raise HTTPException(401, "Invalid credentials", headers=NO_STORE)
        response.headers.update(NO_STORE)
        response.set_cookie(
            COOKIE, result.token, max_age=SESSION_SECONDS, secure=True,
            httponly=True, samesite="strict", path="/",
        )
        return UserView.from_user(result.user)

    @router.get("/me", response_model=UserView)
    def me(request: Request, response: Response) -> UserView:
        enabled()
        try:
            user = service.principal(request.cookies.get(COOKIE, ""))
        except psycopg.Error:
            raise HTTPException(503, "Identity unavailable", headers=NO_STORE) from None
        if user is None:
            raise HTTPException(401, "Unauthorized", headers=NO_STORE)
        response.headers.update(NO_STORE)
        return UserView.from_user(user)

    @router.post("/logout", status_code=204)
    def logout(request: Request) -> Response:
        mutation(request)
        try:
            service.logout(request.cookies.get(COOKIE, ""))
        except psycopg.Error:
            raise HTTPException(503, "Identity unavailable", headers=NO_STORE) from None
        response = Response(status_code=204, headers=NO_STORE)
        response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict", path="/")
        return response

    return router
