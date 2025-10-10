from abc import ABC
from sqlalchemy import Row

from typing import Any
from sqlalchemy import select, delete, desc
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncSession

#  func, cast
from migrations.schema import (User, Category, Product, Address,
                               Sale, Order, Setting)
from app.enums.enums import Table, Role


class DataBaseAbstract(ABC):

    tables = {
        'user': User,
        'category': Category,
        'product': Product,
        'address': Address,
        'sale': Sale,
        'order': Order,
        'setting': Setting
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_instance(self, table: str,
                           **fields_values: dict[str, int | str]):

        async with self.session.begin():

            table = self.tables[table]
            stm = select(table)

            conditions = [getattr(table, field) == value for
                          field, value in fields_values.items()]

            stm = stm.where(*conditions)

            result = await self.session.scalars(stm)
            result = result.one_or_none()

            if result:
                self.session.expunge(result)

        return result

    async def get_many_execute(self, table: str,
                               columns: list[str],
                               order_by: str | None = None,
                               to_desc=False,
                               **fields_values) -> list[Row[Any]]:

        async with self.session.begin():

            table = self.tables[table]
            columns_ = [getattr(table, col, None) for col in columns]

            stm = select(*columns_)

            if fields_values:

                conditions = [getattr(table, field) == value for
                              field, value in fields_values.items()]

                stm = stm.where(*conditions)

            order_col = getattr(table, order_by) if order_by else columns_[0]

            if to_desc:
                stm = stm.order_by(desc(order_col))
            else:
                stm = stm.order_by(order_col)

            rows = await self.session.execute(stm)
            result = rows.all()

            if result:
                self.session.expunge_all()

        return result

    async def add_one(self, table: str = None, instance=None, **data):

        try:

            if not instance:
                table = self.tables[table]
                instance = table(**data)

            self.session.add(instance)
            await self.session.commit()
            self.session.expunge(instance)
            return instance

        except Exception as e:
            print('hello form add one', str(e))
            await self.session.rollback()
            raise

    async def delete(self, table, **fields_values):

        '''with and condition'''

        async with self.session.begin():
            table = self.tables[table]
            stm = delete(table)

            if fields_values:

                condition = [getattr(table, field) == value for
                             field, value in fields_values.items()]

                stm = stm.where(*condition)

            result = await self.session.execute(stm)

        return result.rowcount


class DataBaseProcessing(DataBaseAbstract):

    async def deletion(self, table: str, **fields_values):

        if not fields_values:
            raise ValueError("Delete without conditions is not allowed")

        rowcount = await self.delete(table=table, **fields_values)

        print(f'was deleted {rowcount} row/s')

    async def get_one(self,
                      table: str,
                      target_field: str = None,
                      **fields_values
                      ) -> DeclarativeBase | None | str | int:

        instance = await self.get_instance(table=table, **fields_values)

        if not instance:
            return None
        elif not target_field:
            return instance
        else:
            res = getattr(instance, target_field, None)
            return res

    async def get_keyboard(self, table: str,
                           custom_columns: list[str] = None,
                           **fields_values
                           ) -> list[Row[Any]]:

        columns = ['id', 'name'] if not custom_columns else custom_columns

        res = await self.get_many_execute(table=table, columns=columns,
                                          **fields_values)
        return res

    async def change_role(self, tg_id):

        user = await self.get_instance(table=Table.USER, tg_id=tg_id)

        user.role = Role.USER if user.role == Role.ADMIN else Role.ADMIN

        new_role = user.role

        await self.add_one(instance=user)

        return new_role

    async def recording(self, table, **data):

        if table == Table.USER:
            instance = await self.get_instance(table=table, **data)

            if instance:
                return instance
            else:
                return await self.add_one(table=table, **data)

        return await self.add_one(table=table, **data)
