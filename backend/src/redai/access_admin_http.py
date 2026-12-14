"""REST adapter for group and project-role template administration."""
from collections.abc import Callable
from uuid import UUID

import psycopg
from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from redai.access_admin import (
    AccessAdminService,
    Definition,
    DefinitionChanges,
    DefinitionPage,
    Kind,
)
from redai.identity import InvalidIdentity
from redai.identity_http import COOKIE, NO_STORE
from redai.user_admin import AdminConflict, AdminDenied, AdminUnauthenticated, UserMissing


class DefinitionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    member_ids: list[UUID] = Field(default_factory=list, max_length=250)
    permissions: list[str] = Field(default_factory=list, max_length=50)

    def changes(self) -> DefinitionChanges:
        return DefinitionChanges(self.name, self.member_ids, self.permissions)


class UpdateInput(DefinitionInput):
    revision: int = Field(ge=1)


def access_router(database_url: str, origin: str) -> APIRouter:
    router = APIRouter(prefix="/api/v1/admin/access", tags=["access administration"])
    service = AccessAdminService(database_url)

    def invoke[T](request: Request, response: Response, action: Callable[[str], T]) -> T:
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
            raise HTTPException(404, "definition_not_found", headers=NO_STORE) from None
        except AdminConflict:
            raise HTTPException(409, "stale_revision", headers=NO_STORE) from None
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, "duplicate_name", headers=NO_STORE) from None
        except InvalidIdentity:
            raise HTTPException(422, "invalid_definition", headers=NO_STORE) from None
        except psycopg.Error:
            raise HTTPException(503, "identity_unavailable", headers=NO_STORE) from None

    @router.get("/{kind}", response_model=DefinitionPage)
    def definitions(
        kind: Kind, request: Request, response: Response,
        offset: int = Query(default=0, ge=0, le=10000),
        limit: int = Query(default=25, ge=1, le=50),
    ) -> DefinitionPage:
        return invoke(
            request, response, lambda token: service.list_definitions(token, kind, offset, limit),
        )

    @router.post("/{kind}", response_model=Definition, status_code=201)
    def create(
        kind: Kind, payload: DefinitionInput, request: Request, response: Response,
    ) -> Definition:
        return invoke(request, response, lambda token: service.save(token, kind, payload.changes()))

    @router.put("/{kind}/{target}", response_model=Definition)
    def update(
        kind: Kind, target: UUID, payload: UpdateInput, request: Request, response: Response,
    ) -> Definition:
        return invoke(request, response, lambda token: service.save(
            token, kind, payload.changes(), target, payload.revision,
        ))

    return router
