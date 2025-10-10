from aiogram.fsm.state import State, StatesGroup


class FSM_Category(StatesGroup):
    showcase = State()
    widget = State()
    name = State()
    discount = State()
    link = State()
    description = State()
    delete = State()
    edit = State()


class FSM_Product(StatesGroup):
    name = State()
    description = State()
    link = State()
    price = State()
    stock = State()
    unit = State()
    step = State()
    show_stok = State()
    tag = State()
