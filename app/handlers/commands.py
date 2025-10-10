from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.handlers.admin_showcase import Role, Table, Window
from asyncpg.exceptions import UniqueViolationError
from sqlalchemy.exc import (
    SQLAlchemyError, DatabaseError, OperationalError,
    IntegrityError, TimeoutError, StatementError
)
router = Router()


@router.message(Command(commands=['restart', 'start', 'change_role']))
async def cmd_start_processing(message: Message, formater: Formater,
                               state: FSMContext, dbp: DataBaseProcessing,
                               tail_cutter: TailCutter):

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
            user_role = await dbp.change_role(message.from_user.id)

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

        text = formater.lexicon.man[Window.START]
        link = None
    else:
        window_object = await dbp.get_one(table=Table.SETTING, name='start')
        text, link = formater.user_setting_text(instance=window_object,
                                                about=Window.START)

    await tail_cutter()

    if link:
        msg = await message.answer_photo(photo=link,
                                         caption=text,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text,
                                   reply_markup=keyboard)

    await state.clear()
    return msg


@router.callback_query(F.data == 'to_main')
async def to_main(callback: CallbackQuery, state: FSMContext,
                  formater: Formater, dbp: DataBaseProcessing):

    user_role = await dbp.get_one(table=Table.USER, target_field='role',
                                  tg_id=callback.from_user.id)
    keyboard = formater.common_keyboard(default_keyboard=user_role)

    if user_role == Role.ADMIN:
        text = formater.lexicon.man[Window.START]
        link = None
    else:
        window_object = await dbp.get_one(table=Table.SETTING, name='start')
        text, link = formater.user_setting_text(instance=window_object,
                                                about=Window.START)

    await callback.message.delete()

    if link:
        msg = await callback.message.answer_photo(photo=link,
                                                  caption=text,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)

    await state.clear()
    return msg


@router.message(Command('test'))
async def testing(message: Message, dbp: DataBaseProcessing,
                  formater: Formater):

    res1 = await dbp.recording(table=Table.USER, tg_id=4444)
    res2 = await dbp.recording(table=Table.ADDRESS, user_id=1, address='blabla')
    print(res1, res2)
