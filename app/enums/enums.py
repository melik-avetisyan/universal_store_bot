from enum import Enum


class Role(str, Enum):
    ADMIN = 'admin'
    USER = 'user'


class Window(str, Enum):
    START = 'start'
    SHOWCASE = 'showcase'
    CATEGORY = 'category'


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
