# main
import asyncio

from config.logging_config import load_logging
from config.config import load_config, Config

from app.bot import main

load_logging()

config: Config = load_config()
asyncio.run(main(config))
