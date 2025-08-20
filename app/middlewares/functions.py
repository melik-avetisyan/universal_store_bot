from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest


class TailCutter:

    def __init__(self, bot: Bot, msg_id, chat_id):
        self.bot = bot
        self.msg_id = msg_id
        self.chat_id = chat_id

    async def __call__(self):
        try:
            await self.bot.delete_message(message_id=self.msg_id,
                                          chat_id=self.chat_id,)
        except TelegramBadRequest:
            try:
                await self.bot.edit_message_reply_markup(
                    message_id=self.msg_id,
                    chat_id=self.chat_id,
                    reply_markup=None
                )
            except TelegramBadRequest as e:
                if "message is not modified" in str(e):
                    pass
                else:
                    raise e


async def plug():
    return None
