from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession


from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.enums import ParseMode

from config.config import Config
from app.db.connection import get_connection
from app.lexicon.lexicon import Lexicon

from app.middlewares.middleware import (LexiconMiddleware,
                                        SessionMiddleware,
                                        CutterMiddleWare)

from app.handlers import (admin_handlers,)


async def main(config: Config):

    redis = Redis(host=config.redis.host)
    storage = RedisStorage(redis=redis)

    bot = Bot(token=config.tgbot.token,
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=storage)

    SessionFabric: AsyncSession = await get_connection(config)

    await dp.start_polling(bot, SessionFabric=SessionFabric, Lexicon=Lexicon)
