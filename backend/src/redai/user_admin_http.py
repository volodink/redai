"""REST adapter for administration; every request is independently authorized."""
from collections.abc import Callable
from typing import TypeVar
from uuid import UUID

import psycopg
from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from redai.identity import InvalidIdentity, LoginThrottled
from redai.identity_http import COOKIE, NO_STORE
from redai.user_admin import (
    AdminConflict,
    AdminDenied,
    AdminUnauthenticated,
    ManagedUser,
    UserAdminService,
    UserChanges,
    UserMissing,
    UserPage,
)

T = TypeVar("T")


class UserInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=1, max_length=254)
    display_name: str = Field(min_length=1, max_length=100)
    is_admin: bool = False
    is_active: bool = True

    def changes(self) -> UserChanges:
        return UserChanges(self.email, self.display_name, self.is_admin, self.is_active)


class CreateUserInput(UserInput):
    password: SecretStr = Field(min_length=15, max_length=256)


class UpdateUserInput(UserInput):
    revision: int = Field(ge=1)
    password: SecretStr | None = Field(default=None, min_length=15, max_length=256)


def admin_router(database_url: str, origin: str) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin/users", tags=["user administration"])
    service = UserAdminService(database_url)

    def invoke(request: Request, response: Response, action: Callable[[str], T]) -> T:
        if not database_url or not origin:
            raise HTTPException(503, "identity_unavailable", headers=NO_STORE)
        if request.method != "GET" and request.headers.getlist("origin") != [origin]:
            raise HTTPException(403, "origin_denied", headers=NO_STORE)
        response.headers.update(NO_STORE)
        try:
            return action(request.cookies.get(COOKIE, ""))
        except AdminUnauthenticated:
            raise HTTPException(401, "unauthorized", headers=NO_STORE) from None
        except AdminDenied:
            raise HTTPException(403, "admin_required", headers=NO_STORE) from None
        except UserMissing:
            raise HTTPException(404, "user_not_found", headers=NO_STORE) from None
        except AdminConflict as exc:
            raise HTTPException(409, str(exc), headers=NO_STORE) from None
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, "duplicate_email", headers=NO_STORE) from None
        except InvalidIdentity:
            raise HTTPException(422, "invalid_user_input", headers=NO_STORE) from None
        except LoginThrottled:
            raise HTTPException(429, "try_later", headers=NO_STORE) from None
        except psycopg.Error:
            raise HTTPException(503, "identity_unavailable", headers=NO_STORE) from None

    @router.get("", response_model=UserPage)
    def users(
        request: Request, response: Response,
        offset: int = Query(default=0, ge=0, le=10000),
        limit: int = Query(default=50, ge=1, le=100),
    ) -> UserPage:
        return invoke(request, response, lambda token: service.list_users(token, offset, limit))

    @router.post("", response_model=ManagedUser, status_code=201)
    def create(payload: CreateUserInput, request: Request, response: Response) -> ManagedUser:
        return invoke(request, response, lambda token: service.create_user(
            token, payload.changes(), payload.password.get_secret_value(),
        ))

    @router.put("/{user_id}", response_model=ManagedUser)
    def update(
        user_id: UUID, payload: UpdateUserInput, request: Request, response: Response,
    ) -> ManagedUser:
        password = payload.password.get_secret_value() if payload.password is not None else None
        return invoke(request, response, lambda token: service.update_user(
            token, user_id, payload.revision, payload.changes(), password,
        ))

    return router
