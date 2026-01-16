
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import ChatMemberUpdatedFilter, KICKED
from aiogram.types import ChatMemberUpdated

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.handlers.admin_category import Role, Table, Window

from random import randint, uniform
from config.log_config import console_handler
import logging


logger = logging.getLogger(__name__)
logger.addHandler(console_handler)
logger.setLevel(logging.INFO)

router = Router()


@router.message(Command(commands=['restart', 'start', 'change_role']))
async def cmd_start_processing(message: Message, formater: Formater,
                               state: FSMContext, dbp: DataBaseProcessing,
                               tail_cutter: TailCutter):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    if message.text in ('/start', '/restart'):

        try:
            user = await dbp.recording(table=Table.USER,
                                       tg_id=message.from_user.id)

        except (TimeoutError) as e:
            logger.info(str(e))
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['db_err'])
            return msg

        except Exception as e:
            logger.info(str(e))
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['base_err'])
            e.telegram_message = msg
            raise

        user_role = user.role

    # добавить зависимость от пароля из setting
    if message.text.startswith('/change_role'):
        try:
            user_role = await dbp.switch_role(message.from_user.id)

        except (TimeoutError) as e:
            logger.info(str(e))
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['db_err'])
            return msg

        except Exception as e:
            logger.info(str(e))
            await tail_cutter()
            msg = await message.answer(text=formater.lexicon.base['base_err'])
            e.telegram_message = msg
            raise

    keyboard = formater.common_keyboard(default_keyboard=user_role)

    if user_role == Role.ADMIN:

        text = formater.lexicon.man[Role.ADMIN][Window.START]
        link = None
    else:
        window_object = await dbp.get_instance(table=Table.SETTING,
                                               name='start')
        text, link = formater.user_setting_text(instance=window_object,
                                                window=Window.START)
    await tail_cutter()

    if link:
        msg = await message.answer_photo(photo=link,
                                         caption=text,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text,
                                   reply_markup=keyboard)

    await state.clear()

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(F.data == 'to_main')
async def to_main(callback: CallbackQuery, state: FSMContext,
                  formater: Formater, dbp: DataBaseProcessing):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    id_from_event = callback.from_user.id

    try:

        user_role = await dbp.get_instance(table=Table.USER,
                                           target_field='role',
                                           tg_id=id_from_event)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard='user')
        text = formater.lexicon.base['base_err']
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    keyboard = formater.common_keyboard(default_keyboard=user_role)

    if user_role == Role.ADMIN:

        text = formater.lexicon.man[Role.ADMIN][Window.START]
        link = None
        await state.clear()

    else:
        try:
            window_object = await dbp.get_instance(table=Table.SETTING,
                                                   name='start')
        except Exception as e:

            keyboard = formater.common_keyboard(default_keyboard='admin')
            text = formater.lexicon.base['base_err']
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)
            await state.clear()
            e.telegram_message = msg
            raise

        text, link = formater.user_setting_text(instance=window_object,
                                                window=Window.START)

    if link:
        msg = await callback.message.answer_photo(photo=link,
                                                  caption=text,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await callback.message.delete()
    await state.set_state(state=None)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=KICKED))
async def member_control(event: ChatMemberUpdated, dbp: DataBaseProcessing):

    tg_id = event.from_user.id

    user_id = await dbp.get_instance(table=Table.USER, target_field='id',
                                     tg_id=tg_id)

    await dbp.change_field_by_id(table=Table.USER, id=user_id,
                                 target_field='is_active',
                                 new_value=False)


@router.message(Command('test'))
async def testing(message: Message, dbp: DataBaseProcessing,
                  formater: Formater):

    statuses = ['new', 'accept', 'delivered', 'canceled_admin',
                'canceled_user']

    await dbp.recording(table=Table.CATEGORY, name='велком комбинат')
    await dbp.recording(table=Table.ADDRESS, user_id=1,
                        name='15-я Парковая дом 45 стр.2 кв.15 этаж 4')
    await dbp.change_field_by_id(table=Table.USER, id=1, target_field='name',
                                 new_value='Dart Wader')
    await dbp.change_field_by_id(table=Table.USER, id=1, target_field='phone',
                                 new_value='123456789012')
    for i in range(1, 4):

        names = ['сосиска', 'сарделька', 'докторская']

        product = {
            'id': i,
            'category_id': 1,
            'name': names[i-1],
            'description': None,
            'link': None,
            'price': 100*i,
            'unit': 'кг.',
            'step': round(1/i, 1),
            'in_stock': True}

        await dbp.recording(table=Table.PRODUCT, **product)

    for i in range(55):
        index = i % 5
        status = statuses[index]
        await dbp.recording(table=Table.ORDER, address_id=1,
                            user_id=1, user_comment='testing',
                            status=status)

    for i in range(1, 56):
        order_id = i
        basket = {}

        for j in range(1, 4):
            product_id = j
            price = randint(100, 200)
            amount = round(uniform(0.1, 10), 1)
            basket[product_id] = [amount, 'xxx', price, 'xxx']

        sale_list = formater.to_sale_table(basket=basket, order_id=order_id)
        await dbp.add_many(table=Table.SALE, data=sale_list)


@router.message(Command('test2'))
async def testing2(message: Message, dbp: DataBaseProcessing,
                   formater: Formater, tail_cutter: TailCutter):

    statuses = ['new', 'accept', 'delivered', 'canceled_admin',
                'canceled_user']

    for i in range(200):
        index = i % 5
        status = statuses[index]
        await dbp.recording(table=Table.ORDER, address_id=1,
                            user_id=1, user_comment='to_del',
                            status=status)


@router.message(Command('db_err'))
async def testing3(message: Message, dbp: DataBaseProcessing,
                   formater: Formater, tail_cutter: TailCutter,
                   state: FSMContext):
    basket = {'2': [1.0, 'сарделька', 200, 'кг.'],
              '3': [1.2, 'докторская', 300, 'кг.'],
              '1': [3.0, 'сосиска', 100, 'кг.']}

    try:
        await dbp.order_create(address_id=8, user_id=1, user_comment='rr',
                               basket=basket)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text,
                                   reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise


@router.message(Command('base_err'))
async def testing4(message: Message, dbp: DataBaseProcessing,
                   formater: Formater, tail_cutter: TailCutter,
                   state: FSMContext):

    try:
        1/0

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text,
                                   reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise
