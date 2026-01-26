from enum import Enum


class Role(str, Enum):
    ADMIN = 'admin'
    USER = 'user'


class Entity(str, Enum):
    PRODUCT = 'product'
    CATEGORY = 'category'
    BASKET = 'basket'
    CAROUSEL = 'carousel'
    U_SETTING = 'user_setting'
    A_MAILING = 'admin_mailing'


class Window(str, Enum):
    START = 'start'
    SHOWCASE = 'showcase'
    CATEGORY = 'category'
    CATEGORY_FILL = 'category_filling'
    WIDGET = 'widget'
    PRODUCT = 'product'
    PRODUCT_FILL = 'product_filling'
    BASKET = 'basket'
    SETTING = 'setting'
    ORDER = 'order'
    ORDER_LIST = 'order_list'
    ORDER_CHANGE = 'order_change'
    MAILING = 'mailing'


class Table(str, Enum):
    USER = 'user'
    CATEGORY = 'category'
    PRODUCT = 'product'
    ADDRESS = 'address'
    SALE = 'sale'
    ORDER = 'order'
    SETTING = 'setting'
    ADMIN = 'admin'


class Settings(str, Enum):
    pass


class Status(str, Enum):
    NEW = 'new'
    ACCEPT = 'accept'
    CANCELED_ADM = 'canceled_admin'
    CANCELED_USER = 'canceled_user'
    DELIVERED = 'delivered'
