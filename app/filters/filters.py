from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from app.roles.roles import UserRole
from app.db.processing import DataBaseProcessing


class UserRoleFilter(BaseFilter):

    def __init__(self, user_role: UserRole):
        self.user_role = user_role

    async def __call__(self, event: CallbackQuery | Message,
                       dbp: DataBaseProcessing):

        role = await dbp.get_role(tg_id=event.from_user.id)

        return role in self.user_role if role else 0
