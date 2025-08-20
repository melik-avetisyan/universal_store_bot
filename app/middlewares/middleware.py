from collections.abc import Awaitable, Callable
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from aiogram.fsm.context import FSMContext
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message

from app.db.processing import DataBaseProcessing
from app.middlewares.functions import TailCutter, plug
from app.keyboards_text.formater import Formater
from app.lexicon.lexicon import Lexicon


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

        SessionFabric: AsyncSession = data.get('SessionFabric')

        async with SessionFabric() as session:
            try:
                data['dbp'] = DataBaseProcessing(session)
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
            print('current msg', msg['msg_id'])

            data['tail_cutter'] = TailCutter(bot=data['bot'],
                                             msg_id=msg['msg_id'],
                                             chat_id=msg['chat_id'])
        else:
            print('msg: none')
            data['tail_cutter'] = plug

        event = await handler(event, data)

        print('after handling new msg', event.message_id, type(event))

        if isinstance(event, Message):
            msg_id = event.message_id
            chat_id = event.chat.id
            await state.update_data(msg={'msg_id': msg_id, 'chat_id': chat_id})

        return event
