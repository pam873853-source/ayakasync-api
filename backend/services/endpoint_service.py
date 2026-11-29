from sqlalchemy.orm import Session

from backend.models import APIEndpoint, User


def endpoint_public(endpoint: APIEndpoint) -> dict:
    return {
        "id": endpoint.id,
        "slug": endpoint.slug,
        "name": endpoint.name,
        "description": endpoint.description,
        "category": endpoint.category,
        "method": endpoint.method,
        "path": endpoint.path,
        "is_active": endpoint.is_active,
        "is_public": endpoint.is_public,
        "requires_api_key": endpoint.requires_api_key,
        "parameters": endpoint.parameters or [],
        "request_example": endpoint.request_example or {},
        "response_example": endpoint.response_example or {},
        "request_limit": endpoint.request_limit,
        "provider": endpoint.provider,
        "sort_order": endpoint.sort_order,
    }


def active_endpoints(db: Session) -> list[APIEndpoint]:
    return db.query(APIEndpoint).filter(APIEndpoint.is_active == True).order_by(APIEndpoint.category, APIEndpoint.sort_order, APIEndpoint.name).all()


def find_endpoint_by_path(db: Session, method: str, path: str) -> APIEndpoint | None:
    normalized = path.rstrip("/")
    return (
        db.query(APIEndpoint)
        .filter(APIEndpoint.method == method.upper(), APIEndpoint.path == normalized, APIEndpoint.is_active == True)
        .first()
    )


def get_endpoint(db: Session, slug: str) -> APIEndpoint | None:
    return db.query(APIEndpoint).filter(APIEndpoint.slug == slug).first()


def create_endpoint(db: Session, data: dict, admin: User | None) -> APIEndpoint:
    endpoint = APIEndpoint(**data, created_by=admin.id if admin else None)
    db.add(endpoint)
    db.flush()
    return endpoint


def update_endpoint(db: Session, endpoint: APIEndpoint, data: dict) -> APIEndpoint:
    for key, value in data.items():
        if value is not None:
            setattr(endpoint, key, value)
    db.add(endpoint)
    return endpoint
