from abc import ABC

from sqlalchemy import select, func, cast, delete
from sqlalchemy.ext.asyncio import AsyncSession

from migrations.schema import User, Category, Product, Address, Sale, Order


class DataBaseAbstract(ABC):
    tables = {
        'user': User,
        'category': Category,
        'product': Product,
        'address': Address,
        'sale': Sale,
        'order': Order
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_one(self, table: str, field: str, value: str):

        table = self.tables[table]
        stm = select(table).where(getattr(table, field) == value)
        result = await self.session.scalars(stm)
        result = result.one_or_none()

        return result

    async def add_one(self, table, **data):

        table = self.tables[table]
        one = table(**data)
        self.session.add(one)
        await self.session.commit()


class DataBaseProcessing(DataBaseAbstract):

    async def add_user(self, **user_data):

        user = await self.get_one(table='user', field='tg_id',
                                  value=user_data['tg_id'])
        if not user:
            await self.add_one(table='user', **user_data)

    async def get_role(self, tg_id):

        one = await self.get_one(table='user', field='tg_id', value=tg_id)
        return getattr(one, 'role') if one else None

    async def change_role(self, tg_id):

        user = await self.get_one(table='user', field='tg_id', value=tg_id)
        user.role = 'user' if user.role == 'admin' else 'admin'

        self.session.add(user)
        await self.session.commit()
        return user.role

    async def first_page_stat(sefl):
        return 'products in showcase: \n' \
               'closed orders: \n' \
               'process orders: \n' \
               'income in month: \n' \
               'middle check: '
