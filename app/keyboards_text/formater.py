from datetime import datetime
from aiogram import Bot
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup,
                           ReplyKeyboardMarkup, KeyboardButton,
                           KeyboardButtonRequestUser, BotCommand)
from sqlalchemy import Row
from sqlalchemy.orm import DeclarativeBase
from typing import Any
from app.enums.enums import Role, Entity
from app.lexicon.lexicon import Lexicon


class Formater:

    def __init__(self, lexicon: Lexicon):
        self.lexicon = lexicon

    def dynamic_keyboard(self,
                         data: list[Row[int, str]],
                         default_kb: str = None,
                         last_button: str = None,
                         case: str = None
                         ) -> InlineKeyboardMarkup:
        if case:
            sticker = self.lexicon.base['stiker_case'][case]
        else:
            sticker = ''

        dynamic_dict = {str(row[0]): f'{sticker} {row[1][:64]}'
                        for row in data}

        keyboard = self.common_keyboard(dyncamic_keyboard=dynamic_dict,
                                        default_keyboard=default_kb,
                                        last_button=last_button)
        return keyboard

    def common_keyboard(self,
                        *args,
                        default_keyboard: str = None,
                        dyncamic_keyboard: dict = None,
                        last_button: str = None,
                        args_width=1, kwargs_width=1, dict_width=1,
                        **kwargs
                        ) -> InlineKeyboardMarkup:

        keyboard = InlineKeyboardBuilder()
        buttons = []

        # поиск в lexicon buttons
        if args:
            buttons = [InlineKeyboardButton(
                       text=self.lexicon.buttons[value],
                       callback_data=value) for value in args]

            keyboard.row(*buttons, width=args_width)

        # кнопка передана в виде callback_data=text, kwargs
        if kwargs:
            buttons = [InlineKeyboardButton(
                       text=value, callback_data=key) for key,
                       value in kwargs.items()]
            keyboard.row(*buttons, width=kwargs_width)

        # кастомный словарь
        if dyncamic_keyboard:
            buttons = [InlineKeyboardButton(
                       text=value, callback_data=key) for key, value
                       in dyncamic_keyboard.items()]
            keyboard.row(*buttons, width=dict_width)

        # строгое наличие в lexicon keyboards
        if default_keyboard:
            buttons = [InlineKeyboardButton(
                       text=value, callback_data=key) for key, value
                       in self.lexicon.keyboards[default_keyboard].items()]

            keyboard.row(*buttons, width=dict_width)

        #  поиск в lexicon buttons
        if last_button:
            buttons = [InlineKeyboardButton(
                       text=self.lexicon.buttons[last_button],
                       callback_data=last_button)]

            keyboard.row(*buttons, width=1)

        return keyboard.as_markup()

    def to_text(self,
                data: dict[str, str | int | bool],
                template: str,
                role: str,
                ) -> str:

        res = ''
        inner_data = {**data}

        if template == Entity.PRODUCT:

            per_one = self.lexicon.product['per_one']
            is_in_stock: bool = inner_data.get('in_stock')

            stock: str = (self.lexicon.product['in_stock']['in_stock']
                          if is_in_stock else
                          self.lexicon.product['in_stock']['out_of_stock'])

            inner_data['in_stock'] = stock

        for key, value in self.lexicon.templates[template].items():
            if role in value:

                field = inner_data.get(key)

                literal = '' if role == Role.USER else value[0]
                punctuation = (': ' if role == Role.ADMIN else per_one
                               if key == 'unit' else '')
                text = (str(field) if field else '-' if
                        role == Role.ADMIN else '')
                sep = '' if role == Role.USER and key == 'price' else '\n'

                res += literal+punctuation+text+sep

        return res

    def to_dict(self,
                instance: DeclarativeBase,
                template: str
                ) -> dict[str:str]:

        result = {field: getattr(instance, field, None) for field in
                  self.lexicon.templates[template]}

        return result

    def user_setting_text(self,
                          instance: DeclarativeBase | None,
                          window: str) -> tuple[str, str]:

        standart_text = self.lexicon.man[Role.USER][window]

        if not instance:
            return standart_text, None

        else:
            custom_text = getattr(instance, 'description')
            link = getattr(instance, 'link', None)
            text = custom_text if custom_text else standart_text

            return text, link

    def to_radio_kb(self,
                    instance: dict[str: str | None | int],
                    field: str,
                    entity: str,
                    dict_width: int = None,
                    last_button: str = None
                    ) -> InlineKeyboardMarkup:

        value_for_compare = instance.get(field)

        if field == 'in_stock':
            value_for_compare = (self.lexicon.product[field]['in_stock']
                                 if value_for_compare else
                                 self.lexicon.product[field]['out_of_stock'])

        template = getattr(self.lexicon, entity)
        template = template[field]

        yes = self.lexicon.base['radio_icon']['yes']
        no = self.lexicon.base['radio_icon']['no']

        radio_dict = {key: yes+value if value == value_for_compare
                      else no+value for key, value in template.items()}

        keyboard = self.common_keyboard(dyncamic_keyboard=radio_dict,
                                        last_button=last_button,
                                        dict_width=dict_width)

        return keyboard

    def carousel_kb(self,
                    amount: int,
                    unit: str,
                    current_index: int,
                    length: int,
                    last_button: str = None) -> InlineKeyboardMarkup:

        product_counter = f'{current_index+1}/{length}'
        product_amount = f'{round(amount, 2)} {unit}'

        carousel_dict = self.lexicon.keyboards['carousel']
        carousel_dict['product_counter'] = product_counter
        carousel_dict['amount'] = product_amount

        keyboard = self.common_keyboard(dyncamic_keyboard=carousel_dict,
                                        dict_width=3,
                                        last_button=last_button)

        return keyboard

    def show_basket(self,
                    basket: dict[str, tuple[float, str, int, str, int]],
                    verbose: bool = False,
                    order: bool = False) -> str:

        result = ''

        if verbose:

            if not order:
                result += f'{self.lexicon.basket['basket']}\n\n'
            else:
                result += '\n'

            for position in basket.values():

                if position[0] > 0:
                    amount = position[0]
                    name = position[1]
                    price = position[2]
                    unit = position[3]
                    summa = int(amount*price)

                    result += (f'{self.lexicon.basket['tag']} '
                               f'{name} {price}{self.lexicon.basket['rub']}'
                               f'{self.lexicon.basket['slash']}{unit} '
                               f'{self.lexicon.basket['per']} {amount}{unit} '
                               f'{self.lexicon.basket['equal']} '
                               f'{str(summa)} \n\n')

        result += (f'\n{self.lexicon.basket['basket']}' if not verbose else
                   self.lexicon.basket['total'])

        basket_amount = sum(1 for row in basket.values() if row[0] > 0)
        total_money = sum([row[0]*row[2] for row in basket.values()], 0)
        total_money = int(total_money)

        match basket_amount:
            case quantity if quantity == 0 or quantity >= 5:
                result += f'{str(quantity)} {self.lexicon.basket['0_5_pos']}'
            case quantity if 2 <= quantity <= 4:
                result += f'{str(quantity)} {self.lexicon.basket['2_4_pos']}'
            case quantity if quantity == 1:
                result += f'{str(quantity)} {self.lexicon.basket['1_pos']}'

        result += f'{str(total_money)}{self.lexicon.basket['rub']}'

        if order:
            result += f'\n{self.lexicon.base['line1']}'

        return result

    def show_addresses(self, data: list[Row[Any]]) -> str:

        result = self.lexicon.user_setting['my_addresses']
        tag = self.lexicon.base['address']

        for row in data:
            result += tag+row[1]+'\n\n'

        return result

    def to_sale_table(self,
                      basket: dict[int, list[float, int]],
                      order_id: int
                      ) -> list[dict[str, int | float]]:

        sale_list = []

        for key, value in basket.items():

            position = {}
            position['сustomer_order_id'] = order_id
            position['product_id'] = int(key)
            position['amount'] = value[0]
            position['cost'] = value[1]

            sale_list.append(position)

        return sale_list

    def to_basket(self,
                  raw_baskets: list[list[Row[int, float, str, int, str, int]]],
                  ) -> list[dict[str, tuple[float, str, int, str, int]]]:

        baskets = []

        for basket in raw_baskets:
            order = {}
            for position in basket:
                key = str(position[0])
                amount = position[1]
                name = position[2]
                cost = position[3]
                unit = position[4]
                sale_id = position[5]

                order[key] = [amount, name, cost, unit, sale_id]

            baskets.append(order)

        return baskets

    def show_orders(self,
                    orders: list[Row[Any]],
                    baskets: list[dict[str, tuple[float, str, int, str, int]]],
                    show_user: bool = False
                    ) -> str:

        '''order.id[0], order.status[1], order.user_comment[2],
           order.admin_comment[3], order.created_at[4], address.name[5],
           user.tg_id[6], user.name[7], user.phone[8]

           {sale.product_id: [sale.amount, product.name,
                       sale.cost, product.unit]}'''

        result = ''
        tg_id = self.lexicon.admin_order['tg_id']
        for index, order in enumerate(orders):

            if baskets[index]:

                if show_user:
                    user = f'{tg_id}{order[6]}\n{order[7]}\n{order[8]}\n\n'
                else:
                    user = ''

                number = (self.lexicon.user_order['number']
                          .format(order_id=order[0]))
                status_value = self.lexicon.user_order['statuses'][order[1]]
                status = (self.lexicon.user_order['status'].
                          format(order_status=status_value))
                address = order[5]

                u_comment = self.lexicon.user_order['user_comment']
                u_comment = (u_comment + order[2]
                             if order[2] else u_comment + ' -\n')

                a_comment = self.lexicon.user_order['admin_comment']
                a_comment = (a_comment + '\n' + order[3]
                             if order[3] else a_comment + ' -\n')

                date = order[4]
                if not isinstance(date, str):
                    date = date.strftime('%d.%m.%y')

                basket = self.show_basket(basket=baskets[index],
                                          verbose=True, order=True)

                result += (number + '\n' + date + '\n' + status + '\n\n'
                           + address + '\n\n' + user + u_comment + '\n' +
                           a_comment + '\n' + basket)

        return result

    def to_orders_dynamic_kb(self, data: list[Row[int, datetime, str, str]],
                             case: str,
                             page: int | None = None,
                             book: int | None = None,
                             widget: bool = True,
                             sticker: str = None
                             ) -> InlineKeyboardMarkup:

        dynamic_dict = {}
        tag = (self.lexicon.base['stiker_case'][sticker]
               if sticker else '')

        for row in data:
            key = str(row[0])
            status = (self.lexicon.user_order['statuses'][row[3]]
                      if case == 'user' and not sticker else '')
            date = row[1].strftime('%d.%m.%y')
            address = row[2]

            button_text = f'{tag}#{key}  {date}  {status} {address}'
            dynamic_dict[key] = button_text[:64]

        if widget:
            widget_dict = self.lexicon.keyboards['order_widget'][case]
            page_str = self.lexicon.user_order['page']
            of = self.lexicon.user_order['of']
            widget_dict['page_counter'] = f'{page_str} {page} {of} {book}'
        else:
            widget_dict = None

        keyboard = self.common_keyboard(dyncamic_keyboard=widget_dict,
                                        last_button='back',
                                        dict_width=3, **dynamic_dict)

        return keyboard

    def admin_orders_stat(self, stat: list[Row[str, int]]) -> str:

        text = self.lexicon.admin_order['stat']

        for key, value in self.lexicon.user_order['statuses'].items():
            for item in stat:
                if key == item[0]:
                    text += f'{value}  {item[1]}\n'

        if not stat:
            text += self.lexicon.admin_order['empty']
        else:
            text += '\n'

        return text

    def reply_keyboard(self):

        add_admin_text = self.lexicon.admin_setting['buttons']['add_admin']
        del_admin_text = self.lexicon.admin_setting['buttons']['del_admin']
        back = self.lexicon.admin_setting['buttons']['back']

        add_admin = KeyboardButton(text=add_admin_text,
                                   request_user=KeyboardButtonRequestUser(
                                       request_id=42
                                   ))
        del_admin = KeyboardButton(text=del_admin_text,
                                   request_user=KeyboardButtonRequestUser(
                                       request_id=666
                                   ))
        back = KeyboardButton(text=back)

        keyboard = ReplyKeyboardMarkup(keyboard=[[add_admin],
                                                 [del_admin],
                                                 [back]],
                                       resize_keyboard=True)
        return keyboard

    async def set_menu(self, bot: Bot, environment: str):

        if environment == 'dev':
            menu_commands = [BotCommand(command=key, description=value)
                             for key, value in
                             self.lexicon.menu['dev'].items()]
        else:
            menu_commands = [BotCommand(command=key, description=value)
                             for key, value in
                             self.lexicon.menu['prod'].items()]

        await bot.set_my_commands(menu_commands)
