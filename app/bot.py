from redis.asyncio import Redis, ConnectionPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from aiogram import Bot, Dispatcher

from aiogram.fsm.storage.redis import RedisStorage

from config.config import Config
from app.db.connection import get_connection

from app.middlewares.middleware import (FormaterMiddleware,
                                        SessionMiddleware,
                                        CutterMiddleWare,
                                        MailMiddleware,
                                        BaseLoggerMiddleware,
                                        Formater, Lexicon)
# from app.middlewares.middleware import TimeMiddleware
from app.handlers import (admin_category,
                          admin_product,
                          commands,
                          user_shopping,
                          user_setting,
                          user_basket,
                          user_orders,
                          admin_orders,
                          admin_setting,
                          admin_mailing)


async def main(config: Config):

    pool = ConnectionPool(
            host=config.redis.host,
            max_connections=50)

    redis = Redis(connection_pool=pool)

    storage = RedisStorage(redis=redis)
    formater = Formater(Lexicon())

    bot = Bot(token=config.tgbot.token)
    dp = Dispatcher(storage=storage)

    # dp.update.middleware(TimeMiddleware())
    dp.update.middleware(BaseLoggerMiddleware())
    dp.update.middleware(MailMiddleware())
    dp.update.middleware(CutterMiddleWare())
    dp.update.middleware(FormaterMiddleware())
    dp.update.middleware(SessionMiddleware())

    dp.include_router(commands.router)
    dp.include_router(admin_category.router)
    dp.include_router(admin_product.router)
    dp.include_router(admin_orders.router)
    dp.include_router(admin_setting.router)
    dp.include_router(admin_mailing.router)
    dp.include_router(user_shopping.router)
    dp.include_router(user_setting.router)
    dp.include_router(user_basket.router)
    dp.include_router(user_orders.router)

    SessionFabric: async_sessionmaker[AsyncSession] = (
                                            await get_connection(config))
    await formater.set_menu(bot)
    await dp.start_polling(bot, session_fabric=SessionFabric)
