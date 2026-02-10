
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
import logging
import os


logger = logging.getLogger('debug')
router = Router()


@router.message(Command(commands=['restart', 'start']))
async def cmd_start_processing(message: Message, formater: Formater,
                               state: FSMContext, dbp: DataBaseProcessing,
                               tail_cutter: TailCutter):

    # log_data = await state.get_data()
    # log_state = await state.get_state()
    # logger.info(f'START \n{log_data}\n{log_state}')

    user_tg_id = message.from_user.id

    try:

        if message.text == '/start':

            await dbp.recording(table=Table.USER,
                                tg_id=user_tg_id)

        environment = os.getenv('ENVIRONMENT')

        if environment == 'dev':

            user_role = await dbp.get_instance(table=Table.USER,
                                               target_field='role',
                                               tg_id=user_tg_id)

        if environment == 'prod':

            admins_list = await dbp.get_admins()

            user_role = (Role.ADMIN if user_tg_id in admins_list
                         else Role.USER)

        if user_role == Role.ADMIN:

            text = formater.lexicon.man[Role.ADMIN][Window.START]

            if environment == 'dev':
                text += formater.lexicon.man[Role.ADMIN]['start_dev']

            keyboard = formater.common_keyboard(
                                            default_keyboard=Role.ADMIN)
            link = None

        else:
            window_object = await dbp.get_instance(table=Table.SETTING,
                                                   name='start')
            text, link = formater.user_setting_text(instance=window_object,
                                                    window=Window.START)
            keyboard = formater.common_keyboard(default_keyboard=user_role)

        await tail_cutter()

        if link:
            msg = await message.answer_photo(photo=link,
                                             caption=text,
                                             reply_markup=keyboard)
        else:
            msg = await message.answer(text=text,
                                       reply_markup=keyboard)

        await state.clear()

    except Exception as e:

        # add admin alert here(RabbitMQ)
        exception_text = formater.lexicon.base['base_err']

        environment = os.getenv('ENVIRONMENT')

        if environment == 'dev':
            user_role = Role.USER

        else:
            admins_list = os.getenv('ADMINS')
            admins_list = list(map(int, admins_list.split(',')))
            user_role = (Role.ADMIN if user_tg_id in admins_list
                         else Role.USER)

        exception_text += formater.lexicon.man[user_role][Window.START]

        if environment == 'dev' and user_role == Role.ADMIN:
            exception_text += formater.lexicon.man[Role.ADMIN]['start_dev']

        keyboard = formater.common_keyboard(default_keyboard=user_role)

        await tail_cutter()

        msg = await message.answer(text=exception_text, reply_markup=keyboard)

        await state.clear()
        e.telegram_message = msg
        raise

    # log_data = await state.get_data()
    # log_state = await state.get_state()
    # logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.message(Command('change_role'))
async def cmd_change_role_processing(message: Message, dbp: DataBaseProcessing,
                                     state: FSMContext, formater: Formater,
                                     tail_cutter: TailCutter):

    environment = os.getenv('ENVIRONMENT')

    if environment == 'prod':
        return None

    # log_data = await state.get_data()
    # log_state = await state.get_state()
    # logger.info(f'START \n{log_data}\n{log_state}')

    user_tg_id = message.from_user.id

    try:

        user_role = await dbp.switch_role(user_tg_id)

        if user_role == Role.ADMIN:

            text = formater.lexicon.man[Role.ADMIN][Window.START]
            text += formater.lexicon.man[Role.ADMIN]['start_dev']
            keyboard = formater.common_keyboard(
                                            default_keyboard=Role.ADMIN)
            link = None

        else:
            window_object = await dbp.get_instance(table=Table.SETTING,
                                                   name='start')
            text, link = formater.user_setting_text(instance=window_object,
                                                    window=Window.START)
            keyboard = formater.common_keyboard(default_keyboard=user_role)

        await tail_cutter()

        if link:
            msg = await message.answer_photo(photo=link,
                                             caption=text,
                                             reply_markup=keyboard)
        else:
            msg = await message.answer(text=text,
                                       reply_markup=keyboard)

        await state.clear()

    except Exception as e:

        # add admin alert here(RabbitMQ)
        exception_text = formater.lexicon.base['base_err']

        exception_text += formater.lexicon.man[Role.USER][Window.START]
        keyboard = formater.common_keyboard(default_keyboard=Role.USER)

        await tail_cutter()

        msg = await message.answer(text=exception_text, reply_markup=keyboard)

        await state.clear()
        e.telegram_message = msg
        raise

    # log_data = await state.get_data()
    # log_state = await state.get_state()
    # logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(F.data == 'to_main')
async def to_main(callback: CallbackQuery, state: FSMContext,
                  formater: Formater, dbp: DataBaseProcessing):

    # log_data = await state.get_data()
    # log_state = await state.get_state()
    # logger.info(f'START \n{log_data}\n{log_state}')

    user_tg_id = callback.from_user.id

    try:

        environment = os.getenv('ENVIRONMENT')

        if environment == 'dev':

            user_role = await dbp.get_instance(table=Table.USER,
                                               target_field='role',
                                               tg_id=user_tg_id)

        if environment == 'prod':

            admins_list = await dbp.get_admins()

            user_role = (Role.ADMIN if user_tg_id in admins_list
                         else Role.USER)

        if user_role == Role.ADMIN:

            text = formater.lexicon.man[user_role][Window.START]

            if environment == 'dev':
                text += formater.lexicon.man[Role.ADMIN]['start_dev']

            keyboard = formater.common_keyboard(
                                            default_keyboard=user_role)
            link = None

        else:
            window_object = await dbp.get_instance(table=Table.SETTING,
                                                   name='start')
            text, link = formater.user_setting_text(instance=window_object,
                                                    window=Window.START)
            keyboard = formater.common_keyboard(default_keyboard=user_role)

        await callback.message.delete()

        if link:
            msg = await callback.message.answer_photo(photo=link,
                                                      caption=text,
                                                      reply_markup=keyboard)
        else:
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)

        await state.set_state(state=None)

    except Exception as e:

        # add admin alert here(RabbitMQ)
        exception_text = formater.lexicon.base['base_err']

        environment = os.getenv('ENVIRONMENT')

        if environment == 'dev':
            user_role == Role.USER

        else:
            admins_list = os.getenv('ADMINS')
            admins_list = list(map(int, admins_list.split(',')))
            user_role = (Role.ADMIN if user_tg_id in admins_list
                         else Role.USER)

        exception_text += formater.lexicon.man[user_role][Window.START]
        keyboard = formater.common_keyboard(default_keyboard=user_role)

        await callback.message.delete()

        msg = await callback.answer(text=exception_text, reply_markup=keyboard)

        await state.clear()
        e.telegram_message = msg
        raise

    # log_data = await state.get_data()
    # log_state = await state.get_state()
    # logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=KICKED))
async def member_control(event: ChatMemberUpdated, dbp: DataBaseProcessing):

    tg_id = event.from_user.id

    user_id = await dbp.get_instance(table=Table.USER, target_field='id',
                                     tg_id=tg_id)

    await dbp.change_field_by_id(table=Table.USER, id=user_id,
                                 target_field='is_active',
                                 new_value=False)


# fill bot's db fake data
@router.message(Command('add_data'))
async def testing(message: Message, dbp: DataBaseProcessing,
                  formater: Formater):

    logger.info('START')

    check = await dbp.check_test_data()

    if check:
        logger.info('OUT with no changes')
        return None

    user = await dbp.recording(table=Table.USER,
                               tg_id=1234567890,
                               name='Darth Vader',
                               phone='890636924017')

    address = await dbp.recording(table=Table.ADDRESS,
                                  user_id=user.id,
                                  name='15-я Парковая дом 45 стр.2 кв.19'
                                  'этаж 4 домофон 56к1234')

    category = await dbp.recording(table=Table.CATEGORY,
                                   name='ПАПА Может')

    statuses = ['new', 'accept', 'delivered', 'canceled_admin',
                'canceled_user']

    names = ['Сосиска', 'Сарделька', 'Докторская']

    product_ids = []
    order_ids = []

    # make 3 different porducts
    for i in range(3):

        product = {
            'category_id': category.id,
            'name': names[i],
            'description': None,
            'link': None,
            'price': 100*(i+1),
            'unit': 'кг.',
            'step': round(1/(i+1), 1),
            'in_stock': True}

        product = await dbp.recording(table=Table.PRODUCT, **product)
        product_ids.append(product.id)

    # make 55 different orders
    for i in range(55):
        index = i % 5
        status = statuses[index]
        order = await dbp.recording(table=Table.ORDER,
                                    address_id=address.id,
                                    user_id=user.id,
                                    user_comment='testing_data_bla_bla',
                                    status=status)

        order_ids.append(order.id)

    # fill to 55 orders sale-lists
    for i in range(55):

        order_id = order_ids[i]
        basket = {}

        for j in range(3):
            product_id = product_ids[j]
            price = randint(100, 300)
            amount = round(uniform(0.1, 10), 1)
            basket[product_id] = [amount, price]

        sale_list = formater.to_sale_table(basket=basket, order_id=order_id)

        await dbp.add_many(table=Table.SALE, data=sale_list)

    logger.info('OUT 200')
