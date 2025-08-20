from aiogram.fsm.state import State, StatesGroup


class FSM_Cathegory(StatesGroup):
    name = State()
    description = State()
    tag = State()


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
