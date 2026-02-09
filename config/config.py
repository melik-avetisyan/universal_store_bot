from environs import Env
from dataclasses import dataclass
import logging

logger = logging.getLogger('program_load')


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
    password: str


@dataclass
class Config:
    tgbot: TgBot
    db: DataBase
    redis: Redis
    environment: str


def load_config() -> Config:

    env = Env()
    env.read_env(override=True)

    admins = env.str('ADMINS', None)
    environment = env('ENVIRONMENT')

    if admins:

        admins = list(map(int, admins.split(",")))

    elif not admins and environment == 'prod':

        logger.info('Loading Error! ADMINS is empty in "prod" environment, '
                    'look .env.example')
        return None

    tgbot = TgBot(token=env('BOT_TOKEN'),
                  admins=admins)

    db = DataBase(system_user=env('POSTGRES_USER'),
                  password=env('POSTGRES_PASSWORD'),
                  host=env('POSTGRES_HOST'),
                  dbname=env('POSTGRES_DB'))

    redis = Redis(host=env('REDIS_HOST'),
                  password=env.str('REDIS_PASSWORD', None))

    config = Config(tgbot=tgbot, db=db, redis=redis,
                    environment=environment)

    logger.info('Config successfully load')

    return config
