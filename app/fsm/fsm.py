from aiogram.fsm.state import State, StatesGroup


class FSM_Category(StatesGroup):

    showcase = State()
    widget = State()
    name = State()
    link = State()
    description = State()
    delete = State()
    edit = State()


class FSM_Product(StatesGroup):

    widget = State()
    edit = State()
    delete = State()
    owerview = State()
    view = State()
    name = State()
    description = State()
    link = State()
    price = State()
    unit = State()
    step = State()
    in_stock = State()


class FSM_User_Shopping(StatesGroup):

    showcase = State()
    category = State()
    product = State()


class FSM_User_Setting(StatesGroup):

    main = State()
    addresses = State()
    delete_address = State()
    add_address = State()
    edit_address = State()
    profile = State()
    edit_name = State()
    edit_phone = State()
    add_edit_address = State()


class FSM_Basket(StatesGroup):

    owerview = State()
    edit_choose = State()
    edit_carousel = State()
    comment_add = State()
    registration_name = State()
    registration_phone = State()
    registration_address = State()
    choose_address = State()


class FSM_User_Order(StatesGroup):

    owerview = State()
    cancel = State()
    close = State()
    show_order = State()


class FSM_Admin_Order(StatesGroup):

    owerview = State()
    new = State()
    accept = State()
    delivered = State()
    canceled_user = State()
    canceled_admin = State()
    show_order = State()
    change_order = State()
    change_status = State()
    change_comment = State()
    change_amount = State()
    input_amount = State()


class FSM_Admin_Setting(StatesGroup):

    owerview = State()
    start = State()
    showcase = State()
    admin = State()
    input = State()


class FSM_Admin_Mailing(StatesGroup):

    owerview = State()
    input = State()