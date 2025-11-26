from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.handlers.admin_category import Role, Table, Window
from sqlalchemy.exc import (
    OperationalError,
    TimeoutError
)
router = Router()


@router.message(Command(commands=['restart', 'start', 'change_role']))
async def cmd_start_processing(message: Message, formater: Formater,
                               state: FSMContext, dbp: DataBaseProcessing,
                               tail_cutter: TailCutter):

    log_state = await state.get_data()
    print('start cmd_start/restart/change_role', log_state)

    if message.text in ('/start', '/restart'):

        try:
            user = await dbp.recording(table=Table.USER,
                                       tg_id=message.from_user.id)

        except (TimeoutError, OperationalError) as e:
            print(str(e),
                  'hello from handlers.commands.cmd_start')
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['db_err'])
            return msg

        except Exception as e:
            print(str(e),
                  'hello from handlers.commands.cmd_start')
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['base_err'])
            e.telegram_message = msg
            raise e

        user_role = user.role

    # добавить зависимость от пароля из setting
    if message.text.startswith('/change_role'):

        try:
            user_role = await dbp.switch_role(message.from_user.id)

        except (TimeoutError, OperationalError) as e:
            print(str(e),
                  'hello from handlers.commands.cmd_start')
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['db_err'])
            return msg

        except Exception as e:
            print(str(e),
                  'hello from handlers.commands.cmd_start')
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['base_err'])
            e.telegram_message = msg
            raise e

    keyboard = formater.common_keyboard(default_keyboard=user_role)

    if user_role == Role.ADMIN:

        text = formater.lexicon.man[Role.ADMIN][Window.START]
        link = None
    else:
        window_object = await dbp.get_instance(table=Table.SETTING,
                                               name='start')
        text, link = formater.user_setting_text(instance=window_object,
                                                window=Window.START)

    await tail_cutter()

    if link:
        msg = await message.answer_photo(photo=link,
                                         caption=text,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text,
                                   reply_markup=keyboard)

    await state.clear()
    log_state = await state.get_data()
    print('out cmd_start/restart/change_role', log_state)
    return msg


@router.callback_query(F.data == 'to_main')
async def to_main(callback: CallbackQuery, state: FSMContext,
                  formater: Formater, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start to main', log_state_data, log_state_state)
    user_role = await dbp.get_instance(table=Table.USER, target_field='role',
                                       tg_id=callback.from_user.id)

    keyboard = formater.common_keyboard(default_keyboard=user_role)

    if user_role == Role.ADMIN:
        text = formater.lexicon.man[Role.ADMIN][Window.START]
        link = None
        await state.clear()
    else:
        window_object = await dbp.get_instance(table=Table.SETTING,
                                               name='start')
        text, link = formater.user_setting_text(instance=window_object,
                                                window=Window.START)

    await callback.message.delete()

    if link:
        msg = await callback.message.answer_photo(photo=link,
                                                  caption=text,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await state.set_state(state=None)
    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out to main', log_state_data, log_state_state)
    return msg


@router.message(Command('test'))
async def testing(message: Message, dbp: DataBaseProcessing,
                  formater: Formater, tail_cutter: TailCutter):

    statuses = ['new', 'accept', 'delivered', 'canceled_adm',
                'canceled_user']

    for i in range(100):
        index = i % 5
        status = statuses[index]
        await dbp.recording(table=Table.ORDER, address_id=1,
                            user_id=1, comment='testing',
                            status=status)
