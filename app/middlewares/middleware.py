import time

from collections.abc import Awaitable, Callable
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from aiogram.fsm.context import FSMContext
from aiogram import BaseMiddleware, Bot
from aiogram.types import TelegramObject, Message

from app.db.processing import DataBaseProcessing
from app.middlewares.functions import TailCutter, plug
from app.keyboards_text.formater import Formater
from app.lexicon.lexicon import Lexicon
from app.mailing.mailing import Mailer


class TestMiddleware(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: dict[str, Any]
    ) -> Any:

        print(event)

        await handler(event, data)


class MailMiddleware(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: dict[str, Any]
            ) -> Any:

        bot: Bot = data['bot']
        mailer: Mailer = Mailer(bot)
        data['mailer'] = mailer
        result = await handler(event, data)

        return result


class FormaterMiddleware(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: dict[str, Any]
            ) -> Any:

        data['formater'] = Formater(Lexicon())

        result = await handler(event, data)

        return result


class SessionMiddleware(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: dict[str, Any]
            ) -> Any:

        SessionFabric: async_sessionmaker[AsyncSession] = (
                                            data.get('session_fabric'))

        async with SessionFabric() as session:

            try:

                data['dbp'] = DataBaseProcessing(session)
                result = await handler(event, data)

            except Exception as e:

                if hasattr(e, 'telegram_message'):
                    state = data.get('state')
                    event = e.telegram_message
                    msg_id = event.message_id
                    chat_id = event.chat.id
                    await state.update_data(msg={'msg_id': msg_id,
                                                 'chat_id': chat_id})
                raise e

            finally:
                await session.close()

        return result


class CutterMiddleWare(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, Dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: Dict[str, Any]
            ) -> Any:

        state: FSMContext = data.get('state')
        state_data = await state.get_data()
        msg = state_data.get('msg')

        if not msg:
            data['tail_cutter'] = plug
        else:
            data['tail_cutter'] = TailCutter(bot=data['bot'],
                                             msg_id=msg['msg_id'],
                                             chat_id=msg['chat_id'])

        event = await handler(event, data)

        if isinstance(event, Message):
            msg_id = event.message_id
            chat_id = event.chat.id
            await state.update_data(msg={'msg_id': msg_id, 'chat_id': chat_id})

        return event
