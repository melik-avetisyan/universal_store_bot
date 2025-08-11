from aiogram import Router, F, Bot
from aiogram.filters import StateFilter, and_f, or_f, CommandStart, Command
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.lexicon.lexicon import Lexicon
from app.filters.filters import UserRoleFilter
from app.roles.roles import UserRole

router = Router()

router.message.filter(UserRoleFilter(UserRole.ADMIN))
