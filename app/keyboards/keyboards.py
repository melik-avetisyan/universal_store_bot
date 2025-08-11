from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def common_keyboard(default_keyboard=None, dictionary=None, last_button=None,
                    width_args=1, width_kwargs=1, width=1, lexicon=None,
                    *args, **kwargs
                    ) -> InlineKeyboardMarkup:

    keyboard = InlineKeyboardBuilder()
    buttons = []

    # поиск в lexicon buttons, args
    if args:
        buttons = [InlineKeyboardButton(
                text=lexicon.buttons[value] if value in
                lexicon.buttons else value,
                callback_data=value) for value in args]

        keyboard.row(*buttons, width=width_args)

    # если кнопка передана в виде callback_data=text, kwargs
    if kwargs:
        buttons = [InlineKeyboardButton(
                text=value, callback_data=key) for key,
                value in kwargs.items()]
        keyboard.row(*buttons, width=width_kwargs)

    # кастомный словарь
    if dictionary:
        buttons = [InlineKeyboardButton(
                text=value, callback_data=key) for key,
                value in dictionary.items()]

        keyboard.row(*buttons, width=width)

    # строгое наличие в lexicon keyboards
    if default_keyboard:
        buttons = [InlineKeyboardButton(
                text=value, callback_data=key) for key,
                value in lexicon.keyboards[default_keyboard].items()]

        keyboard.row(*buttons, width=width)

    #  поиск в lexicon buttons
    if last_button:
        buttons = [InlineKeyboardButton(
            text=lexicon.buttons[last_button] if last_button in
            lexicon.buttons else last_button, callback_data=last_button)]

        keyboard.row(*buttons, width=1)

    return keyboard.as_markup()
