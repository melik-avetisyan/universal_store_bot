import logging

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.redis import RedisStorage

from config.config import Config
from app.db.connection import get_connection
from app.filters.filters import RoleFilter, AdminFilter

from app.middlewares.middleware import (FormaterMiddleware,
                                        SessionMiddleware,
                                        CutterMiddleWare,
                                        MailMiddleware,
                                        BaseLoggerMiddleware,
                                        Formater,
                                        Lexicon,
                                        DataBaseProcessing)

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


logger = logging.getLogger('program_load')


async def main(config: Config):

    if not config:
        return None

    redis = Redis(host=config.redis.host,
                  password=config.redis.password)

    storage = RedisStorage(redis=redis)

    dp = Dispatcher(storage=storage)
    bot = Bot(token=config.tgbot.token)

    # dp.update.middleware(TimeMiddleware())
    dp.update.middleware(BaseLoggerMiddleware())
    dp.update.middleware(MailMiddleware())
    dp.update.middleware(CutterMiddleWare())
    dp.update.middleware(FormaterMiddleware())
    dp.update.middleware(SessionMiddleware())

    admin_routers = [admin_category.router,
                     admin_product.router,
                     admin_orders.router,
                     admin_setting.router,
                     admin_mailing.router]

    if config.environment == 'dev':
        router_filter = RoleFilter
    else:
        router_filter = AdminFilter

    for router in admin_routers:
        router.message.filter(router_filter())
        router.callback_query.filter(router_filter())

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

    logger.info('Routers and middlewares is added')
    SessionFabric: async_sessionmaker[AsyncSession] = (
                                await get_connection(config))

    if config.environment == 'prod':

        async with SessionFabric() as session:

            dbp = DataBaseProcessing(session)
            await dbp.load_admins(config.tgbot.admins)
            logger.info('ADMINS ids successfully load')

    formater = Formater(Lexicon())
    await formater.set_menu(bot, config.environment)

    logger.info('Start polling')
    await dp.start_polling(bot, session_fabric=SessionFabric)
