from datetime import datetime
import asyncio
import logging
import asyncpg
from sqlalchemy import Index, UniqueConstraint, text
from sqlalchemy import Integer, ForeignKey, BigInteger, Date, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import AsyncAttrs, create_async_engine

from app.enums.enums import Role, Status
from config.config import load_config, Config
from config.logging_config import load_logging

logger = logging.getLogger('program_load')


class Base(AsyncAttrs, DeclarativeBase):
    __abstract__ = True


class User(Base):
    __tablename__ = 'user_account'

    id = mapped_column(Integer, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, nullable=False,
                                       unique=True)
    role: Mapped[str] = mapped_column(default=Role.USER.value)
    name: Mapped[str | None]
    phone: Mapped[str | None]
    is_active: Mapped[bool] = mapped_column(default=True)

    addresses: Mapped[list['Address']] = relationship(
        back_populates='user', lazy='selectin'
    )

    orders: Mapped[list['Order']] = relationship(
        back_populates='user', lazy='selectin'
    )

    def __repr__(self):
        return f"User(id={self.id}, tg_id={self.tg_id}, " \
               f"phone={self.phone} " \
               f"name={self.name}, role={self.role})"


class Address(Base):
    __tablename__ = 'address'
    __table_args__ = (
        Index('uq_address_name_active',
              'name',
              unique=True,
              postgresql_where=text('is_active IS TRUE')),
    )

    id = mapped_column(Integer, primary_key=True)
    user_id = mapped_column(Integer, ForeignKey('user_account.id'),
                            nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)

    user: Mapped['User'] = relationship(
        back_populates='addresses'
    )
    orders: Mapped[list['Order']] = relationship(
        back_populates='address'
    )

    def __repr__(self):
        return f"Address(id={self.id}, user_id={self.user_id}, " \
               f"address={self.address} comment={self.comment})"


class Category(Base):
    __tablename__ = 'category'
    __table_args__ = (
        Index('uq_category_name_active',
              'name',
              unique=True,
              postgresql_where=text('is_active IS TRUE')),
    )

    id = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    description: Mapped[str | None]
    link: Mapped[str | None]
    is_active: Mapped[bool] = mapped_column(default=True)

    products: Mapped[list['Product']] = relationship(
        back_populates='category', lazy='selectin'
    )

    def __repr__(self):
        return f"Category(id={self.id}, name={self.name}."


class Product(Base):
    __tablename__ = 'product'
    __table_args__ = (
        Index('uq_product_category_id_name_active', 'category_id', 'name',
              unique=True,
              postgresql_where=text('is_active IS TRUE')),
    )

    id = mapped_column(Integer, primary_key=True)
    category_id = mapped_column(Integer, ForeignKey('category.id'),
                                nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    description: Mapped[str | None]
    link: Mapped[str | None]
    price: Mapped[int] = mapped_column(BigInteger)
    unit: Mapped[str]
    step: Mapped[float] = mapped_column(default=1)
    in_stock: Mapped[bool] = mapped_column(default=True)
    is_active: Mapped[bool] = mapped_column(default=True)

    category: Mapped['Category'] = relationship(
        back_populates='products'
    )
    sales: Mapped[list['Sale']] = relationship(
        back_populates='product', lazy='selectin'
    )

    def __repr__(self):
        return f"Product(id={self.id}, category_id={self.category_id}, " \
               f"name={self.name}, price={self.price}, " \
               f"stock_in={self.in_stock}, unit={self.unit})"


class Order(Base):
    __tablename__ = 'customer_order'

    id = mapped_column(Integer, primary_key=True)
    address_id = mapped_column(Integer, ForeignKey('address.id'),
                               nullable=False)
    user_id = mapped_column(Integer, ForeignKey('user_account.id'),
                            nullable=False)
    user_comment: Mapped[str | None]
    admin_comment: Mapped[str | None]
    status: Mapped[str] = mapped_column(default=Status.NEW.value)
    created_at: Mapped[datetime] = mapped_column(
        Date,
        server_default=func.current_date())

    address: Mapped['Address'] = relationship(
        back_populates='orders'
    )

    user: Mapped['User'] = relationship(
        back_populates='orders'
    )

    sales: Mapped[list['Sale']] = relationship(
        back_populates='customer_order', lazy='selectin'
    )

    def __repr__(self):
        return f"Order(id={self.id}, address_id={self.address_id} " \
               f"comment={self.comment}, status={self.status}, " \
               f"created_at={self.created_at})"


class Sale(Base):
    __tablename__ = 'sale'
    __table_args__ = (
        UniqueConstraint('сustomer_order_id', 'product_id',
                         name='uq_sale_сustomer_order_id_product_id'),
    )

    id = mapped_column(Integer, primary_key=True)
    сustomer_order_id = mapped_column(Integer, ForeignKey('customer_order.id'),
                                      nullable=False)
    product_id = mapped_column(Integer, ForeignKey('product.id'),
                               nullable=False)
    amount: Mapped[float]
    cost: Mapped[int] = mapped_column(BigInteger)

    customer_order: Mapped['Order'] = relationship(
        back_populates='sales'
    )
    product: Mapped['Product'] = relationship(
        back_populates='sales'
    )

    def __repr__(self):
        return f"Sale(id={self.id}, сust_order_id={self.сustomer_order_id}," \
               f"product_id={self.product_id}, amount={self.amount})"


class Setting(Base):
    __tablename__ = 'setting'

    id = mapped_column(Integer, primary_key=True)
    name: Mapped[str]
    description: Mapped[str | None]
    link: Mapped[str | None]


class Admin(Base):
    __tablename__ = 'admin_accounts'

    id = mapped_column(Integer, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger)


async def prepare_db(config):

    DATABASE_URL = f'postgresql+asyncpg://{config.db.system_user}' \
                   f':{config.db.password}@{config.db.host}/{config.db.dbname}'

    engine = create_async_engine(DATABASE_URL)

    conn = await asyncpg.connect(
        user=config.db.system_user,
        password=config.db.password,
        host=config.db.host,
        database='postgres')

    db_exists = await conn.fetchval(
        "SELECT 1 FROM pg_database WHERE datname = $1", config.db.dbname)

    if not db_exists:
        await conn.execute(f"CREATE DATABASE {config.db.dbname}")

    await conn.close()

    async with engine.begin() as conn:
        # await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


if __name__ == '__main__':

    load_logging()

    config: Config = load_config()
    asyncio.run(prepare_db(config))
    logger.info('Schema successfully load')
