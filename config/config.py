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
class LoggerSettings:
    log_lvl: str
    log_format: str


@dataclass
class Config:
    tgbot: TgBot
    db: DataBase
    redis: Redis
    log: LoggerSettings


def load_config(path: str | None = None) -> Config:

    env = Env()
    env.read_env(path)

    return Config(
                TgBot(token=env('BOT_TOKEN'),
                      admins=env('ADMINS')),
                DataBase(system_user=env('SYS_USER'),
                         password=env('PASSWORD'),
                         host=env('POSTGRES_HOST'),
                         dbname=env('DB_NAME')),
                Redis(host=env('REDIS_HOST')),
                LoggerSettings(log_lvl=env('LOG_LVL'),
                               log_format=env('LOG_FORMAT'))
                )
