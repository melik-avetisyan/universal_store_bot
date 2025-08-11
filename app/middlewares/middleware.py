from collections.abc import Awaitable, Callable
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from aiogram.fsm.context import FSMContext
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message

from app.db.processing import DB
from app.middlewares.functions import TailCutter, plug


class LexiconMiddleware(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: dict[str, Any]
            ) -> Any:

        Lexicon = data.get('Lexicon')
        data['lexicon'] = Lexicon()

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

        SessionFabric: AsyncSession = data.get('SessionFabric')

        async with SessionFabric() as session:
            try:
                data['db'] = DB(session)
                result = await handler(event, data)

            except Exception:
                raise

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
        user_data = await state.get_data()
        msg = user_data.get('msg')

        if msg:

            data['tail_cutter'] = TailCutter(bot=data['bot'],
                                             msg_id=msg['msg_id'],
                                             chat_id=msg['chat_id'])
        else:
            data['tail_cutter'] = plug

        event = await handler(event, data)

        if isinstance(event, Message):
            msg_id = event.message_id
            chat_id = event.chat.id
            await state.update_data(msg={'msg_id': msg_id, 'chat_id': chat_id})

        return event
