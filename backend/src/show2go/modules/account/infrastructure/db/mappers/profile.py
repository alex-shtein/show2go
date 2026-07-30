"""Маппер Profile: SQLAlchemy Model ↔ Domain Entity."""

from show2go.modules.account.domain.entities.profile import ProfileEntity
from show2go.modules.account.domain.value_objects.enums import Gender
from show2go.modules.account.infrastructure.db.models.profile import ProfileModel


class ProfileMapper:
    """Преобразует ProfileModel ↔ ProfileEntity."""

    @staticmethod
    def to_entity(model: ProfileModel) -> ProfileEntity:
        """Преобразует ProfileModel в ProfileEntity."""
        return ProfileEntity(
            account_id=model.account_id,
            email=model.email,
            username=model.username,
            first_name=model.first_name,
            last_name=model.last_name,
            gender=Gender(model.gender),
            birth_date=model.birth_date,
            is_active=model.is_active,
            is_banned=model.is_banned,
            showcash_balance=model.showcash_balance,
            bio=model.bio,
            avatar_url=model.avatar_url,
            location=model.location,
            created_at=model.created_at,
        )

    @staticmethod
    def to_model(entity: ProfileEntity) -> ProfileModel:
        """Преобразует ProfileEntity в ProfileModel."""
        model = ProfileModel()
        model.account_id = entity.account_id
        model.email = entity.email
        model.username = entity.username
        model.first_name = entity.first_name
        model.last_name = entity.last_name
        model.gender = entity.gender.value
        model.birth_date = entity.birth_date
        model.is_active = entity.is_active
        model.is_banned = entity.is_banned
        model.showcash_balance = entity.showcash_balance
        model.bio = entity.bio
        model.avatar_url = entity.avatar_url
        model.location = entity.location
        model.created_at = entity.created_at
        return model
