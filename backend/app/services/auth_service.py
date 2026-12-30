import jwt
from datetime import datetime, timedelta, timezone
from google.auth.transport import requests
from google.oauth2 import id_token
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.database.user_models import User


def _is_bootstrap_admin(email: str) -> bool:
    admin_emails = {
        item.strip().casefold()
        for item in settings.ADMIN_EMAILS.split(",")
        if item.strip()
    }

    return email.strip().casefold() in admin_emails

def verify_google_token(token: str) -> dict:
    """
    Verify a google ID token and return its trusted claims
    """
    try:
        claims = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )

        if claims.get("iss") not in (
            "accounts.google.com",
            "https://accounts.google.com",
        ):
            raise ValueError("Invalid token issuer")

        if not claims.get("email_verified"):
            raise ValueError("Google email is not verified")

        return claims

    except ValueError as exc:
        raise ValueError("Invalid Google ID token") from exc


def get_or_create_user(db: Session, claims: dict) -> User:
    """
    Find an existing user or register a new google user
    """

    google_sub = claims["sub"]
    email = claims["email"].strip()

    user = (
        db.query(User)
        .filter(User.google_sub == google_sub)
        .first()
    )

    if user:
        user.email = email
        user.full_name = claims.get("name")
        user.profile_picture = claims.get("picture")

        if _is_bootstrap_admin(email):
            user.role = "admin"

        db.commit()
        db.refresh(user)

        return user

    user = User(
        google_sub=google_sub,
        email=email,
        full_name=claims.get("name"),
        profile_picture=claims.get("picture"),
        role="admin" if _is_bootstrap_admin(email) else "user",
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user.user_id),
        "email": user.email,
        "iat": now,
        "exp": expires_at,
        "type": "access",
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )