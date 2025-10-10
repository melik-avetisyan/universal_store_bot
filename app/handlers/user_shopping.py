from aiogram import Router, F, Bot
from aiogram.filters import StateFilter, and_f, or_f, CommandStart, Command
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.handlers.admin_showcase import Role


router = Router()


@router.callback_query(F.data == 'backet')
async def test(callback: CallbackQuery, dbp: DataBaseProcessing):

    await dbp.testing()