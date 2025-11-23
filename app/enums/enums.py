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


class Window(str, Enum):
    START = 'start'
    SHOWCASE = 'showcase'
    CATEGORY = 'category'
    WIDGET = 'widget'
    PRODUCT = 'product'
    BASKET = 'basket'
    U_SETTING = 'user_setting'


class Table(str, Enum):
    USER = 'user'
    CATEGORY = 'category'
    PRODUCT = 'product'
    ADDRESS = 'address'
    SALE = 'sale'
    ORDER = 'order'
    SETTING = 'setting'


class Settings(str, Enum):
    pass


class Status(str, Enum):
    NEW = 'new'
    ACCEPT = 'accept'
    CANCELED_ADM = 'canceled_adm'
    CANCELED_USER = 'canceled_user'
    DELIVERED = 'delivered'
