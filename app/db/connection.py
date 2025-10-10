from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio import (AsyncSession, AsyncEngine,
                                    async_sessionmaker)


async def get_connection(config) -> async_sessionmaker[AsyncSession]:

    DATABASE_URL = f'postgresql+asyncpg://{config.db.system_user}' \
                   f':{config.db.password}@{config.db.host}/{config.db.dbname}'

    engine: AsyncEngine = create_async_engine(DATABASE_URL)
    SessionFabric = async_sessionmaker(engine, expire_on_commit=False)

    return SessionFabric
