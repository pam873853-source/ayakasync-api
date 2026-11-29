from backend.config import get_settings
from backend.database import session_scope
from backend.models import User
from backend.utils.security import hash_password


def main() -> None:
    settings = get_settings()
    if not settings.initial_admin_password:
        raise RuntimeError("INITIAL_ADMIN_PASSWORD is not configured")
    with session_scope() as db:
        existing = db.query(User.id).filter(User.role.in_(["admin", "owner"])).first()
        if existing:
            print("Administrator already exists")
            return
        db.add(
            User(
                username=settings.initial_admin_username,
                email=settings.initial_admin_email,
                display_name=settings.admin_display_name,
                password_hash=hash_password(settings.initial_admin_password),
                role="owner",
                is_active=True,
                is_suspended=False,
                must_change_password=True,
            )
        )
    print("Administrator created; first login requires password change")


if __name__ == "__main__":
    main()
