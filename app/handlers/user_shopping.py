from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.fsm.state import default_state

from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.handlers.admin_category import Table, Window, Entity, Role
from app.fsm.fsm import FSM_User_Shopping
from config.log_config import console_handler
import logging


logger = logging.getLogger(__name__)
logger.addHandler(console_handler)
logger.setLevel(logging.INFO)

router = Router()


@router.callback_query(StateFilter(default_state,
                                   FSM_User_Shopping.category),
                       F.data.in_(['user_showcase', 'back']))
async def user_showcase(callback: CallbackQuery, dbp: DataBaseProcessing,
                        formater: Formater, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_data = await state.get_data()

    try:
        window_object = await dbp.get_instance(table=Table.SETTING,
                                               name='showcase')
        text, link = formater.user_setting_text(instance=window_object,
                                                window=Window.SHOWCASE)

        basket = state_data.get(Entity.BASKET, {})
        basket_text = formater.show_basket(basket=basket)

        categories = await dbp.get_keyboard(table=Table.CATEGORY,
                                            is_active=True)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    keyboard = formater.dynamic_keyboard(data=categories,
                                         last_button='to_main')

    await callback.message.delete()
    if link:
        msg = await callback.message.answer_photo(
                                            photo=link,
                                            caption=text+basket_text,
                                            reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text+basket_text,
                                            reply_markup=keyboard)

    await state.clear()
    await state.update_data(basket={**basket})
    await state.set_state(FSM_User_Shopping.showcase)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_User_Shopping.showcase)
@router.callback_query(FSM_User_Shopping.product, F.data == 'back')
async def category(callback: CallbackQuery, dbp: DataBaseProcessing,
                   formater: Formater, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_data = await state.get_data()

    try:
        if callback.data.isdigit():
            category_id = int(callback.data)
            category_object = await dbp.get_instance(table=Table.CATEGORY,
                                                     id=category_id)
            category = formater.to_dict(instance=category_object,
                                        template=Entity.CATEGORY)
        else:
            category = state_data.get(Entity.CATEGORY)
            category_id = category['id']

        basket = state_data.get(Entity.BASKET)
        basket_text = formater.show_basket(basket=basket)

        products = await dbp.get_keyboard(table=Table.PRODUCT,
                                          is_active=True,
                                          category_id=category_id)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    keyboard = formater.dynamic_keyboard(data=products,
                                         last_button='back')

    text = formater.to_text(data=category, template=Entity.CATEGORY,
                            role=Role.USER)
    text += basket_text
    text += formater.lexicon.man[Role.USER][Window.CATEGORY]

    link = category.get('link')

    await callback.message.delete()
    if link:
        msg = await callback.message.answer_photo(
                                            photo=link,
                                            caption=text,
                                            reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)

    await state.clear()
    await state.set_state(FSM_User_Shopping.category)
    await state.update_data(category={**category}, basket={**basket})

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_User_Shopping.category)
async def product_prepare(callback: CallbackQuery, dbp: DataBaseProcessing,
                          formater: Formater, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_data = await state.get_data()
    category = state_data[Entity.CATEGORY]
    basket = state_data[Entity.BASKET]
    category_id = category['id']
    current_id = int(callback.data)

    try:
        products = await dbp.get_keyboard(table=Table.PRODUCT,
                                          custom_columns=['id'],
                                          is_active=True,
                                          category_id=category_id)

        product_object = await dbp.get_instance(table=Table.PRODUCT,
                                                id=current_id)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    identity_map = [row[0] for row in products]
    current_index = identity_map.index(current_id)

    carousel = {}
    carousel['identity_map'] = identity_map
    carousel['current_index'] = current_index

    product = formater.to_dict(instance=product_object,
                               template=Entity.PRODUCT)
    text = formater.to_text(data=product, template=Entity.PRODUCT,
                            role=Role.USER)
    text += formater.lexicon.man[Role.USER][Window.PRODUCT]

    link = product.get('link')

    current_position = basket.get(callback.data)
    current_amount = current_position[0] if current_position else 0.0

    keyboard = formater.carousel_kb(amount=current_amount,
                                    unit=product['unit'],
                                    current_index=current_index,
                                    length=len(identity_map),
                                    last_button='back')
    if link:
        msg = await callback.message.answer_photo(caption=text,
                                                  photo=link,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await callback.message.delete()

    await state.update_data(carousel={**carousel})
    await state.set_state(FSM_User_Shopping.product)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_User_Shopping.product, F.data != 'to_basket')
async def product_reaction(callback: CallbackQuery, formater: Formater,
                           dbp: DataBaseProcessing, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    if callback.data in ('product_counter', 'amount'):
        if callback.data == 'amount':
            text = formater.lexicon.product['in_basket']
        else:
            text = formater.lexicon.product['in_category']

        await callback.answer(text=text)
        return

    state_data = await state.get_data()
    carousel = state_data[Entity.CAROUSEL]
    basket = state_data[Entity.BASKET]

    current_index = carousel['current_index']
    identity_map = carousel['identity_map']

    if callback.data == 'forward':
        current_index += 1
        current_index = current_index % len(identity_map)

    if callback.data == 'backward':
        current_index -= 1
        if current_index < 0:
            current_index = len(identity_map) - 1

    carousel['current_index'] = current_index
    current_id = identity_map[current_index]
    current_id_str = str(current_id)

    try:
        product_object = await dbp.get_instance(table=Table.PRODUCT,
                                                id=current_id)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    product = formater.to_dict(instance=product_object,
                               template=Entity.PRODUCT)

    if callback.data in ('plus', 'minus'):

        if product['in_stock']:

            position = basket.get(current_id_str)

            if not position:
                name = product['name']
                price = product['price']
                unit = product['unit']
                position = [0.0, name, price, unit]

            if callback.data == 'plus':

                position[0] = round(position[0] + product['step'], 1)
                if position[0] > 1000000:
                    position[0] = 999999
                basket[current_id_str] = position

            else:

                position[0] = round(max(position[0] - product['step'], 0.0), 1)
                basket[current_id_str] = position

        else:
            await callback.answer(text=formater.lexicon.base['stock_alert'],
                                  show_alert=True)
            return

    basket = {key: value for key, value in basket.items() if value[0] > 0}

    text = formater.to_text(data=product, template=Entity.PRODUCT,
                            role=Role.USER)
    text += formater.lexicon.man[Role.USER][Window.PRODUCT]

    current_position = basket.get(current_id_str)
    current_amount = current_position[0] if current_position else 0.0

    keyboard = formater.carousel_kb(amount=current_amount,
                                    unit=product['unit'],
                                    current_index=current_index,
                                    length=len(identity_map),
                                    last_button='back')

    link = product.get('link')

    if link:
        msg = await callback.message.answer_photo(caption=text,
                                                  photo=link,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await callback.message.delete()
    await state.update_data(carousel={**carousel}, basket={**basket})

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg
