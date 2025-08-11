from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from app.roles.roles import UserRole
from app.db.processing import DB


class UserRoleFilter(BaseFilter):

    def __init__(self, *user_roles: UserRole):
        self.user_roles = frozenset(*user_roles)

    def __call__(self, event: CallbackQuery | Message, db: DB):
        
