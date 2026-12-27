from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.dependancies import get_db
from backend.app.schemas.auth import GoogleAuthRequest, UserResponse
from backend.app.services.auth_service import (
    verify_google_token,
    get_or_create_user
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post(
    "/google",
    response_model=UserResponse,
)
def google_login(
    payload: GoogleAuthRequest,
    db: Session = Depends(get_db),
):
    try:
        claims = verify_google_token(payload.id_token)
        user = get_or_create_user(db, claims)

        return user

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google authentication token.",
        )