from math import ceil

from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.fsm.state import default_state

from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Table, Role, Status, Window
from app.fsm.fsm import FSM_User_Order


router = Router()


@router.callback_query(StateFilter(default_state,
                                   FSM_User_Order.cancel,
                                   FSM_User_Order.close),
                       F.data.in_(['user_orders', 'back']))
async def user_orders_owerview(callback: CallbackQuery, state: FSMContext,
                               dbp: DataBaseProcessing, formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start user_orders_owerview', log_state_data, log_state_state)

    tg_id = int(callback.from_user.id)

    try:
        user_id = await dbp.get_instance(table=Table.USER, target_field='id',
                                         tg_id=tg_id)

        orders = await dbp.get_order_or_user_active_orders(tg_id=tg_id)
        order_ids = [row[0] for row in orders]

        raw_baskets = [await dbp.get_basket(order) for order in order_ids]

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    baskets = formater.to_basket(raw_baskets)

    text = formater.lexicon.user_order['active_orders']
    text += formater.show_orders(orders=orders,
                                 baskets=baskets,
                                 show_user=False)
    text += formater.lexicon.man[Role.USER][Window.ORDER]
    text = text[:4000]
    keyboard = formater.common_keyboard(default_keyboard='user_order')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.clear()
    await state.update_data(user_id=user_id)
    await state.set_state(FSM_User_Order.owerview)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out user_orders_owerview', log_state_data, log_state_state)
    return msg


@router.callback_query(FSM_User_Order.cancel)
@router.callback_query(FSM_User_Order.owerview,
                       F.data == 'cancel_order')
async def cancel_processing(callback: CallbackQuery, formater: Formater,
                            dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start cancel_processing', log_state_data, log_state_state)

    try:
        if callback.data.isdigit():

            order_id = int(callback.data)
            await dbp.change_field_by_id(table=Table.ORDER,
                                         id=order_id,
                                         target_field='status',
                                         new_value=Status.CANCELED_USER.value)

        state_data = await state.get_data()
        user_id = state_data['user_id']

        order_ids = await dbp.get_order_ids(user_id=user_id, is_active=True)

        if order_ids:

            orders = await dbp.get_orders_kb(id_list=order_ids)

            keyboard = formater.to_orders_dynamic_kb(data=orders,
                                                     case=Role.USER,
                                                     widget=False,
                                                     sticker='delete')

            text = formater.lexicon.user_order['cancel_choose']
        else:

            text = formater.lexicon.user_order['no_active']
            keyboard = formater.common_keyboard('back')

        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.set_state(FSM_User_Order.cancel)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out cancel_processing', log_state_data, log_state_state)

    return msg


@router.callback_query(StateFilter(FSM_User_Order.owerview,
                                   FSM_User_Order.show_order),
                       F.data.in_(['back', 'close_orders']))
async def show_close_prepare(callback: CallbackQuery,
                             dbp: DataBaseProcessing,
                             formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start show_close_prepare', log_state_data, log_state_state)

    state_data = await state.get_data()
    user_id = state_data['user_id']

    try:
        order_ids = await dbp.get_order_ids(user_id=user_id, is_active=False)

        if len(order_ids) > 10:

            step = formater.lexicon.user_order['orders_on_page']
            page = state_data.get('page', 1)
            low_page = page-1
            book = ceil(len(order_ids)/10)
            await state.update_data(page=page, book=book, order_ids=order_ids)

            order_slice = order_ids[step*low_page:step*page]
            raw_keyboard = await dbp.get_orders_kb(id_list=order_slice)
            keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard,
                                                     page=page,
                                                     book=book,
                                                     case=Role.USER)
            text = formater.lexicon.man[Role.USER][Window.ORDER_LIST]

        else:

            raw_keyboard = await dbp.get_orders_kb(id_list=order_ids)
            keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard,
                                                     case=Role.USER,
                                                     widget=False)
            text = formater.lexicon.user_order['close_short']

        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.set_state(FSM_User_Order.close)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out show_close_prepare', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_User_Order.close, ~ F.data.isdigit())
async def show_close_processing(callback: CallbackQuery, formater: Formater,
                                state: FSMContext, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start show_close_processing', log_state_data, log_state_state)

    state_data = await state.get_data()
    step = formater.lexicon.user_order['orders_on_page']
    page = state_data['page']
    book = state_data['book']
    order_ids = state_data['order_ids']

    if callback.data == 'backward':
        if page == 1:
            await callback.answer()
            return
        page -= 1

    elif callback.data == 'forward':
        if page == book:
            await callback.answer()
            return
        page += 1

    else:
        await callback.answer()
        return

    await state.update_data(page=page)

    low_page = page - 1
    order_slice = order_ids[step*low_page:step*page]

    try:
        raw_keyboard = await dbp.get_orders_kb(id_list=order_slice)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard, page=page,
                                             book=book, case=Role.USER)
    text = formater.lexicon.man[Role.USER][Window.ORDER_LIST]

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out show_close_processing', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_User_Order.close, F.data.isdigit())
async def show_close_order(callback: CallbackQuery, formater: Formater,
                           state: FSMContext, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start show_close_order', log_state_data, log_state_state)

    order_id = int(callback.data)

    try:
        order = await dbp.get_order_or_user_active_orders(order_id=order_id)

        raw_basket = await dbp.get_basket(order_id=order_id)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    raw_baskets = [raw_basket]
    baskets = formater.to_basket(raw_baskets=raw_baskets)

    text = formater.show_orders(orders=order, baskets=baskets)
    keyboard = formater.common_keyboard('back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text,
                                        reply_markup=keyboard)
    await state.set_state(FSM_User_Order.show_order)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out show_close_order', log_state_data, log_state_state)

    return msg
