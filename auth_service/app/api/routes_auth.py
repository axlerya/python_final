from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import AuthUcDep, CurrentUserDep
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPairResponse,
)
from app.schemas.user import UserPublic
from app.docs import responses as doc_responses

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация пользователя",
    responses=doc_responses.register_responses,
)
async def register(data: RegisterRequest, auth_uc: AuthUcDep) -> UserPublic:
    user = await auth_uc.register(data)
    return UserPublic.model_validate(user)


@router.post(
    "/login",
    response_model=TokenPairResponse,
    status_code=status.HTTP_200_OK,
    summary="Вход в систему",
    responses=doc_responses.login_responses,
)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    auth_uc: AuthUcDep,
) -> TokenPairResponse:
    return await auth_uc.login(
        LoginRequest(email=form.username, password=form.password)
    )


@router.post(
    "/refresh",
    response_model=TokenPairResponse,
    status_code=status.HTTP_200_OK,
    summary="Обновление access-токена",
    responses=doc_responses.refresh_responses,
)
async def refresh(data: RefreshRequest, auth_uc: AuthUcDep) -> TokenPairResponse:
    return await auth_uc.refresh(data)


@router.get(
    "/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
    summary="Профиль текущего пользователя",
    responses=doc_responses.me_responses,
)
async def me(user: CurrentUserDep) -> UserPublic:
    return UserPublic.model_validate(user)
