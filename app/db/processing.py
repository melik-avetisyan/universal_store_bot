from abc import ABC
from datetime import datetime
from typing import Any

from sqlalchemy import Row, ScalarResult
from sqlalchemy import select, delete, desc, or_, func, update
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncSession

from migrations.schema import (User, Category, Product, Address,
                               Sale, Order, Setting, Admin)
from app.enums.enums import Table, Role


class DataBaseAbstract(ABC):

    tables = {
        'user': User,
        'category': Category,
        'product': Product,
        'address': Address,
        'sale': Sale,
        'order': Order,
        'setting': Setting,
        'admin': Admin
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    async def _get_one(self, table: str,
                       **fields_values: dict[str, int | str]
                       ) -> DeclarativeBase | None:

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

    async def _get_many_execute(self, table: str,
                                columns: list[str],
                                order_by: str | None = None,
                                to_desc=False,
                                **fields_values) -> list[Row[Any]]:

        '''
        по умолчанию сортировка по первой пререданной в параметр columns
        колоке по возрастающей
        '''

        async with self.session.begin():

            table = self.tables[table]
            _columns = [getattr(table, col) for col in columns]

            stm = select(*_columns)

            if fields_values:

                conditions = [getattr(table, field) == value for
                              field, value in fields_values.items()]

                stm = stm.where(*conditions)

            order_col = getattr(table, order_by) if order_by else _columns[0]

            if to_desc:
                stm = stm.order_by(desc(order_col))
            else:
                stm = stm.order_by(order_col)

            rows = await self.session.execute(stm)
            result = rows.all()

            if result:
                self.session.expunge_all()

        return result

    async def add_one(self, table: str = None,
                      instance: DeclarativeBase = None,
                      **data: dict[str, str | None | int]) -> DeclarativeBase:

        if not instance:
            table = self.tables[table]
            new_record = table(**data)

        async with self.session.begin():

            if data and 'id' in data and data['id'] is not None:
                new_record = await self.session.merge(new_record)

            elif instance:
                new_record = await self.session.merge(instance)

            else:
                self.session.add(new_record)

            await self.session.commit()
            self.session.expunge(new_record)

        return new_record

    async def add_many(self, table: str,
                       data: list[dict[str, int | float]] = None,
                       instances: list[DeclarativeBase] = None):

        async with self.session.begin():

            table = self.tables[table]

            if data:
                for row in data:
                    instance = table(**row)
                    self.session.add(instance)

            else:
                self.session.add_all(*instances)

    async def _delete(self, table, **fields_values):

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

        await self._delete(table=table, **fields_values)

    async def get_instance(self,
                           table: str,
                           target_field: str = None,
                           **fields_values
                           ) -> DeclarativeBase | None | str | int:

        instance = await self._get_one(table=table, **fields_values)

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

        res = await self._get_many_execute(table=table, columns=columns,
                                           **fields_values)
        return res

    async def switch_role(self, tg_id: int) -> str:

        user = await self._get_one(table=Table.USER, tg_id=tg_id)

        user.role = Role.USER if user.role == Role.ADMIN else Role.ADMIN

        new_role = user.role

        await self.add_one(instance=user)

        return new_role

    async def recording(self, table: str = None,
                        instance: DeclarativeBase = None,
                        **data) -> DeclarativeBase:

        if table == Table.USER:

            user = await self._get_one(table=table, **data)

            if user:
                if user.is_active is False:
                    user.is_active = True
                    return await self.add_one(instance=user)
                else:
                    return user
            else:
                return await self.add_one(table=table, **data)

        if instance:
            res = await self.add_one(instance=instance)
        else:
            res = await self.add_one(table=table, **data)

        return res

    async def change_field_by_id(self,
                                 table: str,
                                 id: int,
                                 target_field: str,
                                 new_value: str | int | None,
                                 instance: DeclarativeBase = None):

        if not instance:
            instance = await self._get_one(table=table, id=id)

        setattr(instance, target_field, new_value)
        instance = await self.add_one(instance=instance)

        return instance

    async def get_admins(self) -> list[int]:

        admin = self.tables['admin']

        stmt = select(admin.tg_id)

        async with self.session.begin():

            rows = await self.session.scalars(stmt)
            result = rows.all()

        return result

    async def get_order_or_user_active_orders(self,
                                              tg_id: int = None,
                                              order_id: int = None
                                              ) -> list[Row[Any]]:

        order = self.tables[Table.ORDER]
        user = self.tables[Table.USER]
        address = self.tables[Table.ADDRESS]

        stmt = (select(order.id, order.status, order.user_comment,
                       order.admin_comment, order.created_at, address.name,
                       user.tg_id, user.name, user.phone)
                .select_from(order)
                .join(address)
                .join(user)
                )

        if tg_id:

            stmt = (
                stmt.where(user.tg_id == tg_id)
                .where(or_(order.status == 'new', order.status == 'accept'))
                .order_by(order.id.desc())
                )
        else:
            stmt = stmt.where(order.id == order_id)

        async with self.session.begin():

            rows = await self.session.execute(stmt)
            result = rows.all()

            if result:
                self.session.expunge_all()

        return result

    async def get_basket(self, order_id: list[int]
                         ) -> list[Row[int, float, str, int, str, int]]:

        order = self.tables[Table.ORDER]
        product = self.tables[Table.PRODUCT]
        sale = self.tables[Table.SALE]

        stmt = (select(sale.product_id, sale.amount, product.name,
                       sale.cost, product.unit, sale.id)
                .select_from(order)
                .join(sale)
                .join(product)
                .where(order.id == order_id)
                )

        async with self.session.begin():

            rows = await self.session.execute(stmt)
            result = rows.all()

            if result:
                self.session.expunge_all()

        return result

    async def get_order_ids(self,
                            case: str = None,
                            user_id: int = None,
                            is_active: bool = None,
                            ) -> list[ScalarResult[int]]:

        cases = []
        active = ['new']
        close = ['delivered', 'canceled_admin', 'canceled_user']
        order = self.tables['order']

        if user_id and is_active:
            cases = active
        elif user_id and not is_active:
            cases = close

        stmt = select(order.id)

        if user_id:
            condition = [getattr(order, 'status') == value for value in cases]
            stmt = stmt.where(order.user_id == user_id)
            stmt = stmt.where(or_(*condition))

        else:

            stmt = stmt.where(order.status == case)

        stmt = stmt.order_by(order.id.desc())

        async with self.session.begin():

            rows = await self.session.scalars(stmt)
            result = rows.all()

        return result

    async def get_orders_kb(self, id_list: list[int]
                            ) -> list[Row[int, datetime, str, str]]:

        order = self.tables['order']
        address = self.tables['address']

        stmt = (select(order.id, order.created_at, address.name, order.status)
                .join(address)
                .where(order.id.in_(id_list))
                .order_by(order.id.desc())
                )

        async with self.session.begin():

            rows = await self.session.execute(stmt)
            result = rows.all()

            if result:
                self.session.expunge_all()

        return result

    async def get_admin_orders_stat(self):

        order = self.tables[Table.ORDER]

        stmt = (select(order.status, func.count(order.id))
                .group_by(order.status)
                .order_by(order.status))

        async with self.session.begin():

            rows = await self.session.execute(stmt)
            result = rows.all()

            if result:
                self.session.expunge_all()

        return result

    async def order_update(self, to_change):

        order_condition = []
        sale_condition = []
        sale_del_condition = []

        for key, value in to_change.items():

            res = {}

            if key in ('status', 'admin_comment'):
                res['id'] = value[1]
                res[value[2]] = value[3]
                order_condition.append(res)
            else:
                if value[3] == 0.0:
                    sale_del_condition.append(value[1])
                else:
                    res['id'] = value[1]
                    res[value[2]] = value[3]
                    sale_condition.append(res)

        async with self.session.begin():

            if order_condition:

                table = self.tables['order']
                await self.session.execute(update(table), order_condition,)

            if sale_condition:

                table = self.tables['sale']
                await self.session.execute(update(table), sale_condition,)

            if sale_del_condition:

                table = self.tables['sale']
                stmt = (delete(table).
                        where(table.id.in_(sale_del_condition)))
                await self.session.execute(stmt)

    async def order_create(self,
                           address_id: int,
                           user_id: int,
                           user_comment: str,
                           basket: dict[str, list[float, str, int, str]]
                           ) -> tuple[bool, int]:

        order = self.tables['order']
        sale = self.tables['sale']
        product = self.tables['product']

        async with self.session.begin():

            order_instance = order(address_id=address_id,
                                   user_id=user_id,
                                   user_comment=user_comment)

            self.session.add(order_instance)
            await self.session.flush()

            order_id = order_instance.id

            sale_rows = []

            for product_id, basket_row in basket.items():

                id = int(product_id)
                stmt = select(product).where(product.id == id)
                product_inst = await self.session.scalar(stmt)

                if product_inst.in_stock is True:

                    sale_record = {
                        'сustomer_order_id': order_id,
                        'product_id': id,
                        'amount': basket_row[0],
                        'cost': basket_row[2]
                    }
                    sale_row = sale(**sale_record)
                    sale_rows.append(sale_row)

            if not sale_rows:
                await self.session.rollback()
                return (False, order_id)

            else:
                self.session.add_all(sale_rows)
                await self.session.commit()
                return (True, order_id)

    async def load_admins(self, admins_list: list[int]):

        for admin in admins_list:

            is_exist = await self._get_one(table=Table.ADMIN,
                                           tg_id=admin)
            if not is_exist:
                await self.add_one(table=Table.ADMIN, tg_id=admin)

    async def check_test_data(self) -> DeclarativeBase | None:

        is_exist = await self._get_one(table=Table.USER,
                                       name='Darth Vader')

        return is_exist
