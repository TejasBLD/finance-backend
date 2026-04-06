from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import create_access_token
from app.schemas.user import LoginRequest, TokenOut, UserCreate, UserOut
from app.services.user_service import authenticate_user, create_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Annotated[Session, Depends(get_db)]):
    """
    Register a new user. Default role is 'viewer'.
    Only an admin can assign 'analyst' or 'admin' roles at registration —
    this endpoint is public and always sets role to viewer for safety.
    """
    from app.models.user import Role
    # Public registration always creates a viewer; admins use /users to set roles
    data.role = Role.viewer
    return create_user(db, data)


@router.post("/login", response_model=TokenOut)
def login(data: LoginRequest, db: Annotated[Session, Depends(get_db)]):
    """Authenticate and receive a Bearer JWT token."""
    user = authenticate_user(db, data.email, data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive. Contact an admin.",
        )
    token = create_access_token(user.id, user.role.value)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))
