"""Контроллер профилей пользователей."""

import dataclasses

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, get, patch, post
from litestar.datastructures import UploadFile
from litestar.enums import RequestEncodingType
from litestar.params import Body
from litestar.status_codes import HTTP_200_OK

from show2go.modules.account.application.dtos.profile import UpdateProfileDTO
from show2go.modules.account.application.use_cases.profile import GetMeUseCase, UpdateMeUseCase, UploadAvatarUseCase
from show2go.modules.account.presentation.api.rest.v1.schemas.requests.profile import UpdateProfileBody
from show2go.modules.account.presentation.api.rest.v1.schemas.responses.profile import ProfileResponse


class AccountsController(Controller):
    """Эндпоинты профиля пользователя."""

    path = "/accounts"
    tags = ["Accounts"]

    @get("/me", status_code=HTTP_200_OK)
    @inject
    async def get_me(
        self,
        request: Request,
        use_case: FromDishka[GetMeUseCase],
    ) -> ProfileResponse:
        """Возвращает профиль текущего пользователя."""
        account_id = request.state.account_id
        result = await use_case.execute(account_id=account_id)
        return ProfileResponse(**dataclasses.asdict(result))

    @patch("/me", status_code=HTTP_200_OK)
    @inject
    async def patch_me(
        self,
        request: Request,
        data: UpdateProfileBody,
        use_case: FromDishka[UpdateMeUseCase],
    ) -> ProfileResponse:
        """Обновляет редактируемые поля профиля."""
        account_id = request.state.account_id
        dto = UpdateProfileDTO(
            first_name=data.first_name,
            last_name=data.last_name,
            username=data.username,
            birth_date=data.birth_date,
            bio=data.bio,
            location=data.location,
            clear_avatar=data.clear_avatar,
        )
        result = await use_case.execute(account_id=account_id, dto=dto)
        return ProfileResponse(**dataclasses.asdict(result))

    @post("/me/avatar", status_code=HTTP_200_OK)
    @inject
    async def upload_avatar(
        self,
        request: Request,
        use_case: FromDishka[UploadAvatarUseCase],
        data: UploadFile = Body(media_type=RequestEncodingType.MULTI_PART),
    ) -> ProfileResponse:
        """Загружает аватар и обновляет avatar_url профиля."""
        account_id = request.state.account_id
        content = await data.read()
        content_type = data.content_type or "application/octet-stream"
        result = await use_case.execute(
            account_id=account_id,
            data=content,
            content_type=content_type,
        )
        return ProfileResponse(**dataclasses.asdict(result))
