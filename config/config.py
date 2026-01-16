from environs import Env
from dataclasses import dataclass


@dataclass
class TgBot:
    token: str
    admins: str


@dataclass
class DataBase:
    system_user: str
    password: str
    host: str
    dbname: str


@dataclass
class Redis:
    host: str


@dataclass
class Config:
    tgbot: TgBot
    db: DataBase
    redis: Redis


def load_config(path: str | None = None) -> Config:

    env = Env()
    env.read_env(path)

    return Config(
                TgBot(token=env('BOT_TOKEN'),
                      admins=env('ADMINS')),
                DataBase(system_user=env('POSTGRES_USER'),
                         password=env('POSTGRES_PASSWORD'),
                         host=env('POSTGRES_HOST'),
                         dbname=env('POSTGRES_DB')),
                Redis(host=env('REDIS_HOST')),
                )
