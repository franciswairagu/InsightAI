from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.dependancies import get_db
from backend.app.schemas.auth import (
    GoogleAuthRequest,
    AuthResponse,
    UserResponse
)
from backend.app.services.auth_service import (
    verify_google_token,
    get_or_create_user,
    create_access_token
)
from backend.app.api.dependencies.auth import get_current_user
from backend.app.database.user_models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post(
    "/google",
    response_model=AuthResponse,
)
def google_login(
    payload: GoogleAuthRequest,
    db: Session = Depends(get_db),
):
    try:
        claims = verify_google_token(payload.id_token)
        user = get_or_create_user(db, claims)
        access_token = create_access_token(user)

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google authentication token.",
        ) from error

    # except ValueError as exc:
    #     print(
    #         f"Google token verification error: "
    #         f"{type(exc).__name__}: {exc}"
    #     )
    #     raise ValueError("Invalid Google ID token") from exc


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user