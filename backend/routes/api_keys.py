from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.api_auth import current_session, current_user, verify_csrf
from backend.models import User
from backend.schemas.api_key import APIKeyCreate, APIKeyRename
from backend.services import api_key_service
from backend.utils.response import AppError, success

router = APIRouter(prefix="/api/api-keys", tags=["API Keys"])


def require_csrf(request: Request, db: Session, user: User) -> None:
    verify_csrf(request, current_session(request, db))


@router.post("")
def create_key(payload: APIKeyCreate, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_csrf(request, db, user)
    try:
        key, raw_key = api_key_service.create_api_key(db, user, payload.name)
        db.commit()
        db.refresh(key)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    data = api_key_service.key_public(key)
    data["key"] = raw_key
    return success("API key created. Store it now; it will not be shown again.", data)


@router.get("")
def list_keys(user: User = Depends(current_user), db: Session = Depends(get_db)):
    keys = api_key_service.list_api_keys(db, user.id)
    return success("API keys retrieved", [api_key_service.key_public(key) for key in keys])


@router.patch("/{key_id}/rename")
def rename_key(key_id: int, payload: APIKeyRename, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_csrf(request, db, user)
    try:
        key = api_key_service.rename_api_key(db, user.id, key_id, payload.name)
        db.commit()
        db.refresh(key)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    return success("API key renamed", api_key_service.key_public(key))


@router.post("/{key_id}/revoke")
def revoke_key(key_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_csrf(request, db, user)
    try:
        key = api_key_service.revoke_api_key(db, user.id, key_id)
        db.commit()
        db.refresh(key)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    return success("API key revoked", api_key_service.key_public(key))


@router.delete("/{key_id}")
def delete_key(key_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_csrf(request, db, user)
    try:
        api_key_service.delete_api_key(db, user.id, key_id)
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    return success("API key deleted", {})


@router.post("/{key_id}/regenerate")
def regenerate_key(key_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    require_csrf(request, db, user)
    try:
        key, raw_key = api_key_service.regenerate_api_key(db, user.id, key_id)
        db.commit()
        db.refresh(key)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    data = api_key_service.key_public(key)
    data["key"] = raw_key
    return success("API key regenerated. Store it now; it will not be shown again.", data)
