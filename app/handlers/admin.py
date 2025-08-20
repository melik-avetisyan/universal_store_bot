from aiogram import Router, F, Bot
from aiogram.filters import StateFilter, and_f, or_f, CommandStart, Command
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.filters.filters import UserRoleFilter
from app.roles.roles import UserRole
from app.fsm.fsm import FSM_Cathegory, FSM_Product

router = Router()
router.message.filter(UserRoleFilter(UserRole.ADMIN))


@router.message(Command(commands='restart'))
async def cmd_start(message: Message, formater: Formater,
                    state: FSMContext, dbp: DataBaseProcessing,
                    tail_cutter: TailCutter):

    await state.clear()

    text_data = await dbp.first_page_stat()
    keyboard = formater.common_keyboard(default_keyboard='admin_start')
    text = formater.statistic_text(text_data, about='common')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)
    return msg


#  @router.callback_query(F.data == 'showcase')