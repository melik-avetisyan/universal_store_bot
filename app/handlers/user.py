from aiogram import Router, F, Bot
from aiogram.filters import StateFilter, and_f, or_f, CommandStart, Command
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.handlers.admin import UserRole


router = Router()


@router.message(or_f(CommandStart(), Command(commands='restart')))
async def cmd_start(message: Message, dbp: DataBaseProcessing,
                    formater: Formater, tail_cutter: TailCutter,
                    state: FSMContext):

    if message.text == '/start':
        user_data = {}
        user_data[UserRole.USER.value] = {'tg_id': message.from_user.id}
        await dbp.add_user(**user_data[UserRole.USER.value])
    else:
        await state.clear()

    keyboard = formater.common_keyboard(default_keyboard='user_start')
    text = formater.lexicon.text['greeting_user']
    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)
    return msg


@router.message(Command(commands='change_role'), StateFilter(default_state))
async def cmd_change_role(message: Message, state: FSMContext,
                          tail_cutter: TailCutter, dbp: DataBaseProcessing,
                          formater: Formater):

    new_role = await dbp.change_role(message.from_user.id)

    if new_role == UserRole.ADMIN:

        text_data = await dbp.first_page_stat()
        keyboard = formater.common_keyboard(default_keyboard='admin_start')
        text = formater.statistic_text(text_data, about='common')
    else:
        keyboard = formater.common_keyboard(default_keyboard='user_start')
        text = formater.lexicon.text['greeting_user']

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)
    return msg


@router.callback_query(F.data == 'showcase')
async def showcase(callback: CallbackQuery, tail_cutter: TailCutter,
                   formater: Formater):

    text = 'сейчас выбор между двумя архитектурными стилями витрины \n' \
           'Витрина 1 - продукт на витрине структурирован по катергориям, \n' \
           'Витрина 2 - весь продукт на витрине собран в одном месте.'

    keyboard = formater.common_keyboard(showcase1='Витрина 1',
                                        showcase2='Витрина 2')

    await tail_cutter()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    return msg


@router.callback_query(F.data == 'showcase1')
async def cathegories(callback: CallbackQuery, tail_cutter: TailCutter,
                      formater: Formater):

    text = formater.lexicon.text['potemkin_cathegories']
    keyboard = formater.common_keyboard(default_keyboard='cathegories')

    await tail_cutter()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    return msg


@router.callback_query(F.data == 'showcase2')
async def no_cathegories(callback: CallbackQuery, formater: Formater,
                         tail_cutter: TailCutter):

    text = 'любой текст'
    keyboard = formater.potemkin('продукт ', 'xxx', 21)

    await tail_cutter()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    return msg


@router.callback_query(F.data.in_(['k1', 'k2', 'k3', 'k4']))
async def wiht_cathegories(callback: CallbackQuery, tail_cutter: TailCutter,
                           formater: Formater):

    data = callback.data
    text = f'категория {data[-1]} - любой текст'
    keyboard = formater.potemkin('продукт ', 'xxx', 5)

    await tail_cutter()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    return msg

