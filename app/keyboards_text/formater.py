from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import Row
from sqlalchemy.orm import DeclarativeBase
from typing import Any


class Formater:

    def __init__(self, lexicon):
        self.lexicon = lexicon

    def dynamic_keyboard(self,
                         data: list[Row[Any]],
                         default_kb: str = None,
                         last_button: str = None,
                         case: str = None,
                         couple_colunm: bool = False
                         ) -> InlineKeyboardMarkup:
        if case:
            sticker = self.lexicon.base['stiker_case'][case]
        else:
            sticker = ''

        dynamic_dict = {str(row[0]): f'{sticker} {row[1]}'
                        if not couple_colunm else
                        f'{sticker} {row[1]} {row[2]}' for row in data}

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

    def show_text(self,
                  template: str,
                  data: dict[str, str | int] = None,
                  instance: DeclarativeBase = None,
                  for_admin=True) -> str:

        if instance:
            data = self.to_dict(instance=instance, template=template)

        res = ''

        for key, value in self.lexicon.templates[template].items():

            if (field := data.get(key)):
                if key != 'link' or key != 'id':
                    res += f'{value}: {field}\n'
            else:
                if for_admin and key != 'id':
                    res += f'{value}:-\n'

        if for_admin:
            res += self.lexicon.man[template]

        return res

    def to_dict(self, instance: DeclarativeBase, template: str
                ) -> dict[str:str]:

        result = {field: getattr(instance, field, None) for field in
                  self.lexicon.templates[template]}

        return result

    def user_setting_text(self, instance: DeclarativeBase, about: str
                          ) -> None | str | tuple[str, str]:

        if not instance:

            return self.lexicon.base[about], None

        else:

            if about in ('category', 'product'):

                text = self.show_text(instance=instance,
                                      template=about,
                                      for_admin=False)
            else:
                text = getattr(instance, 'description')

            link = getattr(instance, 'link', None)

            return text, link
