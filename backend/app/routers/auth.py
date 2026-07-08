"""
Authentication router: registration, login, profile management.
Supports:
- Streamlit JSON login
- Swagger OAuth2 Password Bearer login
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=schemas.Token,
    status_code=status.HTTP_201_CREATED
)
def register(
    payload: schemas.UserCreate,
    db: Session = Depends(get_db)
):
    existing = (
        db.query(models.User)
        .filter(models.User.email == payload.email)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail="An account with this email already exists."
        )

    # First registered user becomes admin
    is_first_user = db.query(models.User).count() == 0

    user = models.User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        organization=payload.organization,
        role=(
            models.UserRole.ADMIN
            if is_first_user
            else models.UserRole.USER
        ),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(
        {
            "sub": user.id,
            "role": user.role.value
        }
    )

    return schemas.Token(
        access_token=token,
        user=user
    )


@router.post("/login", response_model=schemas.Token)
async def login(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Supports:
    1. JSON login from Streamlit:
       {
          "email": "...",
          "password": "..."
       }

    2. OAuth2 form login from Swagger:
       username=email
       password=password
    """

    content_type = request.headers.get(
        "content-type",
        ""
    )

    if "application/x-www-form-urlencoded" in content_type:
        # Swagger OAuth2 login
        form = await request.form()

        email = form.get("username")
        password = form.get("password")

    else:
        # Streamlit JSON login
        body = await request.json()

        payload = schemas.UserLogin(
            **body
        )

        email = payload.email
        password = payload.password


    user = (
        db.query(models.User)
        .filter(models.User.email == email)
        .first()
    )

    if (
        not user
        or not verify_password(
            password,
            user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account has been deactivated."
        )


    token = create_access_token(
        {
            "sub": user.id,
            "role": user.role.value
        }
    )


    return schemas.Token(
        access_token=token,
        user=user
    )


@router.get(
    "/me",
    response_model=schemas.UserOut
)
def me(
    current_user: models.User = Depends(get_current_user)
):
    return current_user



@router.put(
    "/me",
    response_model=schemas.UserOut
)
def update_profile(
    payload: schemas.UserUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    if payload.full_name:
        current_user.full_name = payload.full_name

    if payload.organization is not None:
        current_user.organization = payload.organization

    if payload.password:
        current_user.hashed_password = hash_password(
            payload.password
        )

    db.commit()
    db.refresh(current_user)

    return current_user