from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.enums.enums import Role, Table
from app.db.processing import DataBaseProcessing
from app.fsm.fsm import FSM_Category


class UserRoleFilter(BaseFilter):

    def __init__(self, user_role: Role):
        self.user_role = user_role

    async def __call__(self, event: CallbackQuery | Message,
                       dbp: DataBaseProcessing):

        role = await dbp.get_one(table=Table.USER, target_field='role',
                                 tg_id=event.from_user.id)
        if role:
            return role == self.user_role


class CategoryInputValidation(BaseFilter):

    async def __call__(self, event: Message, state: FSMContext):

        state_from_message = await state.get_state()

        if state_from_message == FSM_Category.link and event.photo:

            return {'field': ['link', event.photo[-1].file_id]}

        elif state_from_message == FSM_Category.name and event.text:

            return {'field': ['name', event.text[:63]]}

        elif state_from_message == FSM_Category.description and event.text:

            return {'field': ['description', event.text[:999]]}

        elif (state_from_message == FSM_Category.discount and event.text
              and event.text.isdigit() and 0 <= int(event.text) <= 100):

            return {'field': ['discount', int(event.text)]}

        else:
            return False
