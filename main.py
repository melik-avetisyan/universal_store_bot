import asyncio

from app.bot import main
from config.config import load_config, Config

config: Config = load_config()


asyncio.run(main(config))
