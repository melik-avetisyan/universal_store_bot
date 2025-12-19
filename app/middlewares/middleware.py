import time
import logging

from collections.abc import Awaitable, Callable
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.exc import SQLAlchemyError

from aiogram.fsm.context import FSMContext
from aiogram import BaseMiddleware, Bot
from aiogram.types import TelegramObject, Message, CallbackQuery, Update

from app.db.processing import DataBaseProcessing
from app.middlewares.functions import TailCutter, plug
from app.keyboards_text.formater import Formater
from app.lexicon.lexicon import Lexicon
from app.mailing.mailing import Mailer
from config.log_config import alchemy_handler, base_handler


alchemy_logger = logging.getLogger('alchemy')
alchemy_logger.addHandler(alchemy_handler)
base_logger = logging.getLogger('base')
base_logger.addHandler(base_handler)


class TimeMiddleware(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: dict[str, Any]
    ) -> Any:

        start = time.time()

        result = await handler(event, data)

        delta = time.time() - start
        print(f'\nupdate was handling for {delta:.3f}s\n')

        return result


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
                raise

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


class BaseLoggerMiddleware(BaseMiddleware):

    async def __call__(
            self,
            handler: Callable[[TelegramObject, Dict[str, Any]],
                              Awaitable[Any]],
            event: TelegramObject,
            data: Dict[str, Any]
            ) -> Any:

        try:
            result = await handler(event, data)

        except Exception as e:

            _log_data = {}

            state: FSMContext = data.get('state')

            if state:
                _log_data['state_data'] = await state.get_data()
                _log_data['state_state'] = await state.get_state()

            if isinstance(event, Update):
                real_event = (event.message or
                              event.callback_query or event.edited_message)

                if isinstance(real_event, (Message, CallbackQuery)):
                    _log_data['event'] = real_event.model_dump_json(
                        exclude_none=True)

            if isinstance(e, SQLAlchemyError):
                _log_data['statement'] = getattr(e, 'statement', None)
                _log_data['params'] = getattr(e, 'params', None)
                _log_data['orig_error'] = (str(e.orig) if hasattr(e, 'orig')
                                           else None)

                alchemy_logger.error(f'exception data {_log_data}',
                                     exc_info=True)
            else:
                base_logger.error(f'exception data {_log_data}',
                                  exc_info=True)
            raise

        return result
