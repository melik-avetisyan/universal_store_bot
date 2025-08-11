from abc import ABC

from sqlalchemy.ext.asyncio import AsyncSession

from migrations.schema import User, Category, Product, Address, Sale, Order


class AbstrDataBase(ABC):
    tables = {
        'user': User,
        'category': Category,
        'product': Product,
        'address': Address,
        'sale': Sale,
        'order': Order
    }

    def __init__(self, connection: AsyncSession):
        self.conn = connection


class DB(AbstrDataBase):
    pass
