import logging
from asyncio import sleep
from aiogram import Bot
from config.log_config import mailing_handler


logger = logging.getLogger(__name__)
logger.addHandler(mailing_handler)


class Mailer:

    def __init__(self, bot: Bot):
        self.bot = bot

    async def mailing(self,
                      destination: list[int],
                      text: str = None,
                      photo: str = None) -> tuple[list[int]]:

        bad_chat = []
        good_chat = []

        step = 25
        book = len(destination) // step + 1

        for page in range(book):
            for chat in destination[step * page: step * page + step]:

                try:
                    if photo:
                        await self.bot.send_photo(chat_id=chat, caption=text,
                                                  photo=photo)
                    else:
                        await self.bot.send_message(chat_id=chat, text=text)

                    good_chat.append(chat)

                except Exception:
                    logger.error(f'Mailing exception data: chat_id={chat} '
                                 f'text={text}, photo={photo}\n',
                                 exc_info=True)
                    bad_chat.append(chat)

            await sleep(1)

        return bad_chat, good_chat
