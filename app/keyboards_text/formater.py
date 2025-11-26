from datetime import datetime
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import Row
from sqlalchemy.orm import DeclarativeBase
from typing import Any
from app.enums.enums import Role, Entity
from app.lexicon.lexicon import Lexicon


class Formater:

    def __init__(self, lexicon: Lexicon):
        self.lexicon = lexicon

    def dynamic_keyboard(self,
                         data: list[Row[Any]],
                         default_kb: str = None,
                         last_button: str = None,
                         case: str = None,
                         orders: bool = False
                         ) -> InlineKeyboardMarkup:
        if case:
            sticker = self.lexicon.base['stiker_case'][case]
        else:
            sticker = ''

        if not orders:
            dynamic_dict = {str(row[0]): f'{sticker} {row[1]}'
                            for row in data}
        else:
            dynamic_dict = {str(row[0]):
                            f'{sticker} #{row[0]}  '
                            f'{row[1].strftime('%d.%m.%y')}  {row[2]}'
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
                          window: str):

        if not instance:
            return self.lexicon.man[Role.USER][window], None

        else:
            text = getattr(instance, 'description')
            link = getattr(instance, 'link', None)
            return text, link

    def to_radio_kb(self,
                    instance: dict[str: str | None | int],
                    field: str,
                    entity: str,
                    dict_width: int,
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
                    basket: dict[str, tuple[float, str, int, str]],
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
                    amount = round(position[0], 1)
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

        amount = len(basket)
        total_money = sum([row[0]*row[2] for row in basket.values()], 0)
        total_money = int(total_money)

        match amount:
            case quantity if quantity == 0 or quantity >= 5:
                result += f'{str(quantity)} {self.lexicon.basket['0_5_pos']}'
            case quantity if 2 <= quantity <= 4:
                result += f'{str(quantity)} {self.lexicon.basket['2_4_pos']}'
            case quantity if quantity == 1:
                result += f'{str(quantity)} {self.lexicon.basket['1_pos']}'

        result += f'{str(total_money)}{self.lexicon.basket['rub']}'

        if order:
            result += f'\n{self.lexicon.user_order['line']}'

        return result

    def show_addresses(self, data: list[Row[Any]]) -> str:

        result = self.lexicon.user_setting['my_addresses']
        tag = self.lexicon.base['address']

        for row in data:
            result += tag+row[1]+'\n\n'

        return result

    def to_sale_table(self,
                      basket: dict[int, list[float, str, int, str]],
                      order_id: int
                      ) -> list[dict[str, int | float]]:

        sale_list = []

        for key, value in basket.items():
            position = {}
            position['сustomer_order_id'] = order_id
            position['product_id'] = int(key)
            position['amount'] = value[0]
            position['cost'] = value[2]
            sale_list.append(position)

        return sale_list

    def to_baskets(self,
                   raw_baskets: list[list[Row[int, float, str, int, str]]]
                   ) -> list[dict[str, float, str, int, str]]:

        baskets = []

        for row in raw_baskets:
            basket = {}
            for position in row:
                key = str(position[0])
                amount = position[1]
                name = position[2]
                cost = position[3]
                unit = position[4]
                basket[key] = [amount, name, cost, unit]

            baskets.append(basket)

        return baskets

    def show_orders(self,
                    orders: list[Row[Any]],
                    baskets: list[dict[str, float, str, int, str]],
                    show_user: bool = False
                    ) -> str:

        result = ''
        for index, order in enumerate(orders):

            if baskets[index]:

                if show_user:
                    user = f'\n{order[5]}\n{order[6]}\n{order[7]}\n\n'
                else:
                    user = ''

                number = (self.lexicon.user_order['number']
                          .format(order_id=order[0]))
                status_value = self.lexicon.user_order['statuses'][order[1]]
                status = (self.lexicon.user_order['status'].
                          format(order_status=status_value))
                address = order[3]
                comment = order[2]
                date = order[4].strftime('%d.%m.%y')

                basket = self.show_basket(basket=baskets[index],
                                          verbose=True, order=True)

                result += (number + '\n' + date + '\n' + status + '\n\n'
                           + address + '\n' + user + comment + '\n' + basket)

        return result

    def to_orders_dynamic_kb(self, data: list[Row[int, datetime, str]],
                             page: int, book: int, case: str
                             ) -> InlineKeyboardMarkup:

        dynamic_dict = {str(row[0]):
                        f' #{row[0]}  '
                        f'{row[1].strftime('%d.%m.%y')}  {row[2]}'
                        for row in data}

        widget_dict = self.lexicon.keyboards['order_widget'][case]

        page_str = self.lexicon.user_order['page']
        of = self.lexicon.user_order['of']

        widget_dict['page_counter'] = f'{page_str} {page} {of} {book}'

        keyboard = self.common_keyboard(dyncamic_keyboard=widget_dict,
                                        last_button='back',
                                        dict_width=3, **dynamic_dict)

        return keyboard
