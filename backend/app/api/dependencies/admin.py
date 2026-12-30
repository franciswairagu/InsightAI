from fastapi import Depends, HTTPException, status

from backend.app.api.dependencies.auth import get_current_user
from backend.app.database.user_models import User


def require_admin(
        current_user: User = Depends(get_current_user),
) -> User:

    """Allow access only to users with the admin role"""

    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required."
        )

    return current_user