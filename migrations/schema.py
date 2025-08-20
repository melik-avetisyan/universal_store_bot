from datetime import datetime
import asyncio

import asyncpg
from sqlalchemy import Integer, ForeignKey, BigInteger, Date, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import AsyncAttrs, create_async_engine
from config.config import load_config, Config


config: Config = load_config()


class Base(AsyncAttrs, DeclarativeBase):
    __abstract__ = True


class User(Base):
    __tablename__ = 'user_account'

    id = mapped_column(Integer, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger)
    role: Mapped[str] = mapped_column(default='user')
    name: Mapped[str | None]
    number: Mapped[str | None]

    addresses: Mapped[list['Address']] = relationship(
        back_populates='user', lazy='selectin'
    )
    orders: Mapped[list['Order']] = relationship(
        back_populates='user', lazy='selectin'
    )

    def __repr__(self):
        return f"User(id={self.id}, tg_id={self.tg_id}, "\
               f"name={self.name}, role={self.role})"


class Address(Base):
    __tablename__ = 'address'

    id = mapped_column(Integer, primary_key=True)
    user_id = mapped_column(Integer, ForeignKey('user_account.id'),
                            nullable=False)
    address: Mapped[str]
    comment: Mapped[str | None]

    user: Mapped['User'] = relationship(
        back_populates='addresses'
    )
    orders: Mapped[list['Order']] = relationship(
        back_populates='address', lazy='selectin'
    )

    def __repr__(self):
        return f"Addres(id={self.id}, user_id={self.name}, " \
               f"address={self.address} comment={self.comment})"


class Category(Base):
    __tablename__ = 'category'

    id = mapped_column(Integer, primary_key=True)
    name: Mapped[str]
    description: Mapped[str | None]
    tag: Mapped[str | None]

    products: Mapped[list['Product']] = relationship(
        back_populates='category', lazy='selectin'
    )

    def __repr__(self):
        return f"Category(id={self.id}, name={self.name}, " \
               f"tag={self.tag})"


class Product(Base):
    __tablename__ = 'product'

    id = mapped_column(Integer, primary_key=True)
    category_id = mapped_column(Integer, ForeignKey('category.id'),
                                nullable=False)
    name: Mapped[str]
    description: Mapped[str | None]
    link: Mapped[str | None]
    price: Mapped[int | None]
    stock: Mapped[int | None]
    unit: Mapped[str | None]
    step: Mapped[float | None]
    show_stok: Mapped[bool | None]
    tag: Mapped[str | None]

    category: Mapped['Category'] = relationship(
        back_populates='products'
    )
    sales: Mapped[list['Sale']] = relationship(
        back_populates='product', lazy='selectin'
    )

    def __repr__(self):
        return f"Product(id={self.id}, category_id={self.category_id}, " \
               f"name={self.name}, price={self.price}, " \
               f"stock={self.stock}, unit={self.unit})"


class Order(Base):
    __tablename__ = 'order'

    id = mapped_column(Integer, primary_key=True)
    user_id = mapped_column(Integer, ForeignKey('user_account.id'),
                            nullable=False)
    addres_id = mapped_column(Integer, ForeignKey('address.id'),
                              nullable=False)
    comment: Mapped[str]
    status: Mapped[str]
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
        back_populates='order', lazy='selectin'
    )

    def __repr__(self):
        return f"Order(id={self.id}, user_id={self.user_id}, " \
               f"address_id={self.addres_id}, " \
               f"comment={self.comment}, status={self.status})"


class Sale(Base):
    __tablename__ = 'sale'

    id = mapped_column(Integer, primary_key=True)
    order_id = mapped_column(Integer, ForeignKey('order.id'),
                             nullable=False)
    product_id = mapped_column(Integer, ForeignKey('product.id'),
                               nullable=False)
    amount: Mapped[int]

    order: Mapped['Order'] = relationship(
        back_populates='sales'
    )
    product: Mapped['Product'] = relationship(
        back_populates='sales'
    )

    def __repr__(self):
        return f"Sale(id={self.id}, order_id={self.order_id}, " \
               f"product_id={self.product_id}, amount={self.amount})"


class Setting(Base):
    __tablename__ = 'setting'

    id = mapped_column(Integer, primary_key=True)
    name: Mapped[str]
    description: Mapped[str]
    lint: Mapped[str]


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
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


if __name__ == '__main__':
    asyncio.run(prepare_db(config))
