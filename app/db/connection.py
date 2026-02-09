from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio import (AsyncSession, AsyncEngine,
                                    async_sessionmaker)
from sqlalchemy import text
import logging


error_logger = logging.getLogger('alchemy_err')
info_logger = logging.getLogger('program_load')


async def get_connection(config) -> async_sessionmaker[AsyncSession]:

    DATABASE_URL = f'postgresql+asyncpg://{config.db.system_user}' \
                   f':{config.db.password}@{config.db.host}/{config.db.dbname}'

    engine: AsyncEngine = create_async_engine(DATABASE_URL)

    try:
        async with engine.connect() as conn:
            await conn.execute(text('SELECT 1'))
            info_logger.info('Сonnection with DB established')

    except Exception as e:

        _log_data = {}
        _log_data['statement'] = getattr(e, 'statement', None)
        _log_data['params'] = getattr(e, 'params', None)
        _log_data['orig_error'] = (str(e.orig) if hasattr(e, 'orig')
                                   else None)

        error_logger.error(f'exception data {_log_data}', exc_info=True)
        raise

    SessionFabric = async_sessionmaker(engine, expire_on_commit=False)

    return SessionFabric
