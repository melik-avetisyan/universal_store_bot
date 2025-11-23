from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.enums.enums import Role, Table
from app.db.processing import DataBaseProcessing
from app.fsm.fsm import (FSM_Category,
                         FSM_Product,
                         FSM_User_Setting,
                         FSM_Basket)


class RoleFilter(BaseFilter):

    def __init__(self, user_role: Role) -> bool:
        self.user_role = user_role

    async def __call__(self, event: CallbackQuery | Message,
                       dbp: DataBaseProcessing):

        role = await dbp.get_instance(table=Table.USER, target_field='role',
                                      tg_id=event.from_user.id)
        if role:
            return role == self.user_role


class CategoryInputValidation(BaseFilter):

    async def __call__(self, event: Message, state: FSMContext
                       ) -> list[str]:

        state_from_message = await state.get_state()

        if state_from_message == FSM_Category.link and event.photo:

            return {'field': ['link', event.photo[-1].file_id]}

        elif state_from_message == FSM_Category.name and event.text:

            return {'field': ['name', event.text[:63]]}

        elif state_from_message == FSM_Category.description and event.text:

            return {'field': ['description', event.text[:999]]}

        else:
            return False


class ProductInputValidation(BaseFilter):

    async def __call__(self, event: Message, state: FSMContext
                       ) -> tuple[str, int | float | str]:

        state_from_message = await state.get_state()

        if state_from_message == FSM_Product.link and event.photo:

            return {'field': ['link', event.photo[-1].file_id]}

        elif state_from_message == FSM_Product.name and event.text:

            return {'field': ['name', event.text[:63]]}

        elif state_from_message == FSM_Product.description and event.text:

            return {'field': ['description', event.text[:999]]}

        elif state_from_message == FSM_Product.price and event.text.isdigit():

            return {'field': ['price', int(event.text)]}

        elif state_from_message == FSM_Product.step:

            try:
                step = float(event.text)
                return {'field': ['step', step]}

            except ValueError:
                return False

        else:
            return False


class ProfileInputValidation(BaseFilter):

    async def __call__(self, event: Message, state: FSMContext
                       ) -> list[str]:

        user_state = await state.get_state()

        if user_state in (FSM_User_Setting.edit_name,
                          FSM_Basket.registration_name) and event.text:

            return {'field': ['name', event.text[:100]]}

        elif (user_state in (FSM_User_Setting.add_address,
                             FSM_User_Setting.add_edit_address,
                             FSM_Basket.registration_address)
              and event.text):

            return {'field': ['add_address', event.text[:500]]}

        elif user_state == FSM_Basket.comment_add and event.text:

            return {'field': ['comment', event.text[:350]]}

        elif user_state in (FSM_User_Setting.edit_phone,
                            FSM_Basket.registration_phone) and event.text:

            numbers = [item for item in event.text if item.isdigit()]

            if 10 <= len(numbers) <= 15:

                return {'field': ['phone', ''.join(numbers)]}

            else:
                return False

        else:
            return False
