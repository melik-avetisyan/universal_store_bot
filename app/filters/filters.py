from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.enums.enums import Role, Table
from app.db.processing import DataBaseProcessing
from app.fsm.fsm import (FSM_Category,
                         FSM_Product,
                         FSM_User_Setting,
                         FSM_Basket,
                         FSM_Admin_Order)


class AdminFilter(BaseFilter):

    async def __call__(self, event: Message | CallbackQuery,
                       dbp: DataBaseProcessing):

        admin_list = await dbp.get_admins()
        tg_user_id = event.from_user.id

        return tg_user_id in admin_list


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

            return {'field': ['name', event.text[:75]]}

        elif state_from_message == FSM_Category.description and event.text:

            return {'field': ['description', event.text[:700]]}

        else:
            return False


class ProductInputValidation(BaseFilter):

    async def __call__(self, event: Message, state: FSMContext
                       ) -> tuple[str, int | float | str]:

        state_from_message = await state.get_state()

        if state_from_message == FSM_Product.link and event.photo:

            return {'field': ['link', event.photo[-1].file_id]}

        elif state_from_message == FSM_Product.name and event.text:

            return {'field': ['name', event.text[:75]]}

        elif state_from_message == FSM_Product.description and event.text:

            return {'field': ['description', event.text[:700]]}

        elif (state_from_message == FSM_Product.price and event.text
              and event.text.isdigit()):

            check_digit = int(event.text)
            if check_digit > 9999999999:
                return False

            return {'field': ['price', int(event.text)]}

        elif state_from_message == FSM_Product.step and event.text:

            try:

                step = float(event.text)
                if step > 1000000:
                    return False

                step = round(step, 3)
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

            return {'field': ['name', event.text[:150]]}

        elif (user_state in (FSM_User_Setting.add_address,
                             FSM_User_Setting.add_edit_address,
                             FSM_Basket.registration_address)
              and event.text):

            return {'field': ['add_address', event.text[:500]]}

        elif user_state == FSM_Basket.comment_add and event.text:

            return {'field': ['comment', event.text[:300]]}

        elif user_state in (FSM_User_Setting.edit_phone,
                            FSM_Basket.registration_phone) and event.text:

            numbers = [item for item in event.text if item.isdigit()]

            if 10 <= len(numbers) <= 15:

                return {'field': ['phone', ''.join(numbers)]}

            else:
                return False

        else:
            return False


class OrderInputValidation(BaseFilter):

    async def __call__(self, event: Message, state: FSMContext
                       ) -> str | int | float:

        message_state = await state.get_state()

        if message_state == FSM_Admin_Order.change_comment and event.text:

            return {'field': event.text[:300]}

        elif (message_state == FSM_Admin_Order.input_amount
              and event.text and event.text.isdigit()):

            check_digit = int(event.text)
            if check_digit > 9999999999:
                return False

            return {'field': int(event.text)}

        elif message_state == FSM_Admin_Order.input_amount and event.text:

            try:
                amount = float(event.text)

                if amount > 1000000:
                    return False

                amount = round(amount, 3)
                return {'field': amount}

            except ValueError:
                return False

        else:
            return False


class TextLinkValidation(BaseFilter):

    async def __call__(self, event: Message, state: FSMContext) -> str:

        state_data = await state.get_data()
        field = state_data['field']

        if field == 'description' and event.text:

            return {'result': event.text[:1000]}

        elif field == 'link' and event.photo:

            return {'result': event.photo[-1].file_id}

        else:

            return False
