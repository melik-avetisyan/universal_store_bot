from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.enums import ParseMode

from config.config import Config
from app.db.connection import get_connection

from app.middlewares.middleware import (FormaterMiddleware,
                                        SessionMiddleware,
                                        CutterMiddleWare,
                                        )
from app.handlers import (admin_showcase,
                          user_shopping,
                          commands)


async def main(config: Config):

    redis = Redis(host=config.redis.host)
    storage = RedisStorage(redis=redis)

    bot = Bot(token=config.tgbot.token,
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=storage)

    # dp.update.middleware(TestMiddleware())
    dp.update.middleware(CutterMiddleWare())
    dp.update.middleware(FormaterMiddleware())
    dp.update.middleware(SessionMiddleware())

    dp.include_router(commands.router)
    dp.include_router(admin_showcase.router)
    dp.include_router(user_shopping.router)

    SessionFabric: async_sessionmaker[AsyncSession] = (
                                            await get_connection(config))

    await dp.start_polling(bot, session_fabric=SessionFabric)
