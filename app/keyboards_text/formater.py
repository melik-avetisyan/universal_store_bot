from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


class Formater:

    def __init__(self, lexicon):
        self.lexicon = lexicon

    def statistic_text(self, text_data, about=None):
        return text_data

    def potemkin(self, title, callback, count):

        keyboard = InlineKeyboardBuilder()
        buttons = [InlineKeyboardButton(
                   text=f'{title} {n}',
                   callback_data=f'{callback} {n}') for n in range(1, count+1)]

        keyboard.row(*buttons, width=1)
        return keyboard.as_markup()

    def common_keyboard(self,
                        *args,
                        default_keyboard: str = None,
                        dictionary: dict = None,
                        last_button: str = None,
                        args_width=1, kwargs_width=1, dict_width=1,
                        **kwargs
                        ) -> InlineKeyboardMarkup:

        keyboard = InlineKeyboardBuilder()
        buttons = []

        # поиск в lexicon buttons, args
        if args:
            buttons = [InlineKeyboardButton(
                       text=self.lexicon.buttons[value],
                       callback_data=value) for value in args]

            keyboard.row(*buttons, width=args_width)

        # если кнопка передана в виде callback_data=text, kwargs
        if kwargs:
            buttons = [InlineKeyboardButton(
                       text=value, callback_data=key) for key,
                       value in kwargs.items()]
            keyboard.row(*buttons, width=kwargs_width)

        # кастомный словарь
        if dictionary:
            buttons = [InlineKeyboardButton(
                       text=value, callback_data=key) for key, value
                       in dictionary.items()]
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
