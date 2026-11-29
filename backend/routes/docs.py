import time

import httpx
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas.endpoint import TryItRequest
from backend.services.endpoint_service import active_endpoints, endpoint_public, get_endpoint
from backend.utils.response import AppError, success

router = APIRouter(prefix="/api/docs", tags=["Documentation"])


@router.get("/endpoints")
def list_docs_endpoints(
    db: Session = Depends(get_db),
    q: str | None = None,
    category: str | None = None,
    method: str | None = None,
    limit: int = Query(default=500, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    endpoints = active_endpoints(db)
    if q:
        needle = q.lower()
        endpoints = [
            endpoint
            for endpoint in endpoints
            if needle in endpoint.name.lower()
            or needle in endpoint.description.lower()
            or needle in endpoint.path.lower()
            or needle in endpoint.category.lower()
        ]
    if category:
        endpoints = [endpoint for endpoint in endpoints if endpoint.category.lower() == category.lower()]
    if method:
        endpoints = [endpoint for endpoint in endpoints if endpoint.method == method.upper()]
    total = len(endpoints)
    sliced = endpoints[offset : offset + limit]
    return success("Endpoints retrieved", [endpoint_public(endpoint) for endpoint in sliced], extra_meta={"total": total, "limit": limit, "offset": offset})


@router.get("/endpoints/{slug}")
def get_docs_endpoint(slug: str, db: Session = Depends(get_db)):
    endpoint = get_endpoint(db, slug)
    if not endpoint or not endpoint.is_active:
        raise AppError("Endpoint not found", code=404, error_type="NOT_FOUND")
    return success("Endpoint retrieved", endpoint_public(endpoint))


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    endpoints = active_endpoints(db)
    counts = {}
    for endpoint in endpoints:
        counts[endpoint.category] = counts.get(endpoint.category, 0) + 1
    categories = [{"name": name, "count": count} for name, count in sorted(counts.items())]
    return success("Categories retrieved", categories, extra_meta={"total_endpoints": len(endpoints)})


@router.get("/stats")
def docs_stats(db: Session = Depends(get_db)):
    endpoints = active_endpoints(db)
    methods = {}
    for endpoint in endpoints:
        methods[endpoint.method] = methods.get(endpoint.method, 0) + 1
    return success("Documentation stats retrieved", {"total_endpoints": len(endpoints), "categories": len({endpoint.category for endpoint in endpoints}), "methods": methods})


@router.post("/try-it")
async def try_it(slug: str, payload: TryItRequest, request: Request, db: Session = Depends(get_db)):
    endpoint = get_endpoint(db, slug)
    if not endpoint or not endpoint.is_active:
        raise AppError("Endpoint not found", code=404, error_type="NOT_FOUND")
    headers = {"Content-Type": "application/json"}
    api_key = payload.api_key or request.headers.get("X-API-Key")
    if api_key:
        headers["X-API-Key"] = api_key
    session_cookie = request.cookies.get("ayaka_session")
    csrf = request.headers.get("X-CSRF-Token")
    if session_cookie:
        headers["Cookie"] = f"ayaka_session={session_cookie}"
    if csrf:
        headers["X-CSRF-Token"] = csrf
    transport = httpx.ASGITransport(app=request.app)
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://ayaka-sync-api.local", timeout=60) as client:
            if endpoint.method == "GET":
                response = await client.get(endpoint.path, params=payload.params, headers=headers)
            else:
                response = await client.request(endpoint.method, endpoint.path, params=payload.params, json=payload.body, headers=headers)
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        try:
            body = response.json()
        except ValueError:
            body = {"raw": response.text}
        return success(
            "Try it completed",
            {
                "status_code": response.status_code,
                "response_time": f"{elapsed_ms}ms",
                "response": body,
            },
        )
    except Exception as exc:
        raise AppError("Try it request failed", code=502, error_type="TRY_IT_ERROR", data={"detail": str(exc)}) from exc
