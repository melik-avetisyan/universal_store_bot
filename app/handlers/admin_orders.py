from math import ceil
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Role, Window, Status
from app.filters.filters import RoleFilter, OrderInputValidation
from app.fsm.fsm import FSM_Admin_Order
from app.mailing.mailing import Mailer


router = Router()
router.message.filter(RoleFilter(Role.ADMIN))
router.callback_query.filter(RoleFilter(Role.ADMIN))


@router.callback_query(StateFilter(default_state,
                                   FSM_Admin_Order.new,
                                   FSM_Admin_Order.accept,
                                   FSM_Admin_Order.delivered,
                                   FSM_Admin_Order.canceled_admin,
                                   FSM_Admin_Order.canceled_user),
                       F.data.in_(['admin_orders', 'back']))
async def admin_orders_owerview(callback: CallbackQuery, formater: Formater,
                                dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start admin_orders_owerview]', log_state_data, log_state_state,
          '\n')
    try:
        orders_stat = await dbp.get_admin_orders_stat()

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    text = formater.admin_orders_stat(orders_stat)
    text += formater.lexicon.man[Role.ADMIN][Window.ORDER]
    keyboard = formater.common_keyboard(default_keyboard='admin_order')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.clear()
    await state.set_state(FSM_Admin_Order.owerview)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out admin_orders_owerview]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(StateFilter(FSM_Admin_Order.owerview,
                                   FSM_Admin_Order.show_order),
                       F.data.in_(['new', 'accept', 'delivered',
                                   'canceled_user', 'canceled_admin',
                                   'back']))
async def order_list_prepare(callback: CallbackQuery, state: FSMContext,
                             dbp: DataBaseProcessing, formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start order_list_prepare]', log_state_data, log_state_state, '\n')

    try:
        state_data = await state.get_data()
        await state.clear()

        if callback.data == 'back':
            status = state_data['case']
            order_ids = state_data['order_ids']
        else:
            status = callback.data
            order_ids = await dbp.get_order_ids(case=status)

        await state.update_data(case=status)
        text = formater.lexicon.user_order['statuses'][status]

        if len(order_ids) > 10:

            page = state_data.get('page', 1)
            low_page = page-1
            step = formater.lexicon.admin_order['orders_on_page']
            book = ceil(len(order_ids)/step)
            await state.update_data(page=page, book=book, order_ids=order_ids)

            order_slice = order_ids[low_page*step:page*step]

            raw_keyboard = await dbp.get_orders_kb(id_list=order_slice)

            keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard,
                                                     page=page,
                                                     book=book,
                                                     case=Role.ADMIN)
            text += formater.lexicon.man[Role.ADMIN][Window.ORDER_LIST]

        else:
            await state.update_data(order_ids=order_ids)

            raw_keyboard = await dbp.get_orders_kb(id_list=order_ids)

            keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard,
                                                     case=Role.ADMIN,
                                                     widget=False)
            text += formater.lexicon.admin_order['short_man']

        new_state = getattr(FSM_Admin_Order, status)

        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.set_state(new_state)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out order_list_prepare]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(StateFilter(FSM_Admin_Order.new,
                                   FSM_Admin_Order.accept,
                                   FSM_Admin_Order.canceled_admin,
                                   FSM_Admin_Order.canceled_user,
                                   FSM_Admin_Order.delivered),
                       ~ F.data.isdigit())
async def order_list_processing(callback: CallbackQuery, formater: Formater,
                                dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start order_list_processing]', log_state_data, log_state_state,
          '\n')

    state_data = await state.get_data()
    book = state_data['book']
    page = state_data['page']
    order_ids = state_data['order_ids']
    step = formater.lexicon.admin_order['orders_on_page']
    status = state_data['case']

    command = callback.data

    if command in ('backward', 'fast_backward'):
        if page == 1:
            await callback.answer()
            return None
        page = page - 1 if command == 'backward' else max(page - 3, 1)

    elif command in ('forward', 'fast_forward'):
        if page == book:
            await callback.answer()
            return None
        page = page + 1 if command == 'forward' else min(page + 3, book)

    elif command == 'middle':
        if page == book // 2:
            await callback.answer()
            return None
        page = book // 2

    else:
        await callback.answer()
        return None

    low_page = page-1
    await state.update_data(page=page)

    order_slice = order_ids[low_page*step:page*step]

    try:
        raw_keyboard = await dbp.get_orders_kb(id_list=order_slice)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard,
                                             page=page,
                                             book=book,
                                             case=Role.ADMIN)

    text = text = formater.lexicon.user_order['statuses'][status]
    text += formater.lexicon.man[Role.ADMIN][Window.ORDER_LIST]

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out order_list_processing]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(F.data == 'back', FSM_Admin_Order.change_order)
@router.callback_query(StateFilter(FSM_Admin_Order.new,
                                   FSM_Admin_Order.accept,
                                   FSM_Admin_Order.canceled_admin,
                                   FSM_Admin_Order.canceled_user,
                                   FSM_Admin_Order.delivered),
                       F.data.isdigit())
async def show_order(callback: CallbackQuery, formater: Formater,
                     dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start show_order]', log_state_data, log_state_state, '\n')

    if callback.data.isdigit():
        order_id = int(callback.data)
        status = await state.get_state()
        status = status.split(':')[1]
        await state.update_data(order_id=order_id, case=status)
    else:
        state_data = await state.get_data()
        order_id = state_data['order_id']

    try:
        order = await dbp.get_order_or_user_active_orders(order_id=order_id)
        raw_basket = await dbp.get_basket(order_id=order_id)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    raw_baskets = [raw_basket]
    baskets = formater.to_basket(raw_baskets=raw_baskets)

    text = formater.show_orders(orders=order, baskets=baskets, show_user=True)
    keyboard = formater.common_keyboard('change_order', 'back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text,
                                        reply_markup=keyboard)

    await state.set_state(FSM_Admin_Order.show_order)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out show_order]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(FSM_Admin_Order.show_order, F.data == 'change_order')
async def change_order_prepare(callback: CallbackQuery, formater: Formater,
                               dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start change_order_prepare]', log_state_data, log_state_state,
          '\n')

    state_data = await state.get_data()
    order_id = state_data['order_id']

    try:
        order = await dbp.get_order_or_user_active_orders(order_id=order_id)
        raw_basket = await dbp.get_basket(order_id=order_id)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    raw_baskets = [raw_basket]
    baskets = formater.to_basket(raw_baskets=raw_baskets)

    stage_basket = baskets
    stage_order = [[value for value in order[0]]]
    stage_order[0][4] = stage_order[0][4].strftime('%d.%m.%y')

    to_change: {str, list[str, float | str, str]} = {}

    await state.update_data(stage_basket=stage_basket,
                            stage_order=stage_order,
                            to_change={**to_change})

    text = formater.show_orders(orders=order, baskets=baskets, show_user=True)
    text += formater.lexicon.man[Role.ADMIN][Window.ORDER_CHANGE]
    keyboard = formater.common_keyboard(default_keyboard='change_order',
                                        last_button='back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text,
                                        reply_markup=keyboard)
    await state.set_state(FSM_Admin_Order.change_order)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out change_order_prepare]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(F.data.in_(['change_status', 'change_comment',
                                   'change_amount']),
                       FSM_Admin_Order.change_order)
async def change_reaction(callback: CallbackQuery, formater: Formater,
                          state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start change_reaction]', log_state_data, log_state_state, '\n\n')

    data_text = callback.data

    if data_text in ('change_status', 'change_comment'):
        keyboard = formater.common_keyboard(default_keyboard=data_text,
                                            last_button='back')
    else:
        state_data = await state.get_data()
        basket = state_data['stage_basket'][0]
        raw_kb = [(key, f'{value[1]}  {value[0]} {value[3]}') for key, value
                  in basket.items()]
        keyboard = formater.dynamic_keyboard(data=raw_kb,
                                             last_button='back')

    text = formater.lexicon.admin_order['input'][data_text]

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    new_state = getattr(FSM_Admin_Order, data_text)
    await state.set_state(new_state)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out change_reaction]', log_state_data, log_state_state, '\n\n')

    return msg


@router.callback_query(StateFilter(FSM_Admin_Order.change_amount,
                                   FSM_Admin_Order.change_comment,
                                   FSM_Admin_Order.change_status),
                       F.data.in_(['new', 'accept', 'delivered',
                                   'canceled_user', 'canceled_admin',
                                   'back', 'del_curr_comment']))
async def static_button_processing(callback: CallbackQuery, formater: Formater,
                                   state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start static_button_processing]', log_state_data, log_state_state,
          '\n')

    state_data = await state.get_data()
    basket = state_data['stage_basket']
    order_id = state_data['order_id']
    stage_order = state_data['stage_order']

    if callback.data not in ['back', 'del_curr_comment']:

        stage_order[0][1] = callback.data
        to_change = state_data['to_change']
        to_change['status'] = ['order', order_id, 'status', callback.data]

        await state.update_data(stage_order=stage_order,
                                to_change={**to_change})

    elif callback.data == 'del_curr_comment':

        stage_order[0][3] = None
        to_change = state_data['to_change']
        to_change['admin_comment'] = ['order', order_id, 'admin_comment', None]

        await state.update_data(stage_order=stage_order,
                                to_change={**to_change})

    text = formater.show_orders(orders=stage_order, baskets=basket,
                                show_user=True)
    text += formater.lexicon.man[Role.ADMIN][Window.ORDER_CHANGE]
    keyboard = formater.common_keyboard(default_keyboard='change_order',
                                        last_button='back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Admin_Order.change_order)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out static_button_processing]', log_state_data, log_state_state,
          '\n')

    return msg


@router.callback_query(FSM_Admin_Order.change_amount)
async def amount_input_prepare(callback: CallbackQuery, formater: Formater,
                               state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start amount_input_prepare]', log_state_data, log_state_state,
          '\n')

    current_position = callback.data
    await state.update_data(current_position=current_position)

    keyboard = formater.common_keyboard('zero_amount', 'back')
    text = formater.lexicon.admin_order['input_amount']

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Admin_Order.input_amount)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out amount_input_prepare]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(FSM_Admin_Order.input_amount)
async def amount_zero_back(callback: CallbackQuery, formater: Formater,
                           state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start amount_zero_back]', log_state_data, log_state_state, '\n')

    state_data = await state.get_data()
    stage_basket = state_data['stage_basket']
    current_position = state_data['current_position']

    if callback.data == 'zero_amount':

        to_change = state_data['to_change']

        stage_basket[0][current_position][0] = 0.0
        sale_id = stage_basket[0][current_position][4]

        to_change[current_position] = ['sale', sale_id, 'amount', 0.0,]
        await state.update_data(stage_basket=stage_basket,
                                to_change={**to_change})

    raw_kb = [(key, f'{value[1]}  {value[0]} {value[3]}') for key, value
              in stage_basket[0].items()]
    keyboard = formater.dynamic_keyboard(data=raw_kb, last_button='back')

    text = formater.lexicon.admin_order['input']['change_amount']

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Admin_Order.change_amount)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out amount_zero_back]', log_state_data, log_state_state, '\n')

    return msg


@router.message(StateFilter(FSM_Admin_Order.change_comment,
                            FSM_Admin_Order.input_amount),
                OrderInputValidation())
async def input_processing(message: Message, formater: Formater,
                           state: FSMContext, tail_cutter: TailCutter,
                           field):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start input_processing]', log_state_data, log_state_state, '\n')

    state_data = await state.get_data()
    state_state = await state.get_state()
    stage_basket = state_data['stage_basket']
    stage_order = state_data['stage_order']

    if state_state == FSM_Admin_Order.input_amount:

        current_position = state_data['current_position']

        stage_basket[0][current_position][0] = field
        sale_id = stage_basket[0][current_position][4]

        to_change = state_data['to_change']
        to_change[current_position] = ['sale', sale_id, 'amount', field]

        await state.update_data(stage_basket=stage_basket,
                                to_change={**to_change})

        raw_kb = [(key, f'{value[1]}  {value[0]} {value[3]}') for key, value
                  in stage_basket[0].items()]

        keyboard = formater.dynamic_keyboard(data=raw_kb, last_button='back')

        text = formater.lexicon.admin_order['input']['change_amount']

        await state.set_state(FSM_Admin_Order.change_amount)

    elif state_state == FSM_Admin_Order.change_comment:

        order_id = stage_order[0][0]
        stage_order[0][3] = field
        to_change = state_data['to_change']
        to_change['admin_comment'] = ['order', order_id, 'admin_comment',
                                      field]

        await state.update_data(stage_order=stage_order,
                                to_change={**to_change})

        keyboard = formater.common_keyboard(default_keyboard='change_order',
                                            last_button='back')
        text = formater.show_orders(orders=stage_order, baskets=stage_basket,
                                    show_user=True)

        await state.set_state(FSM_Admin_Order.change_order)

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out input_processing]', log_state_data, log_state_state, '\n')

    return msg


@router.message(StateFilter(FSM_Admin_Order.change_comment,
                            FSM_Admin_Order.input_amount))
async def wrong_input_processing(message: Message, formater: Formater,
                                 state: FSMContext, tail_cutter: TailCutter):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start wrong_input_processing]', log_state_data, log_state_state,
          '\n')

    state_state = await state.get_state()
    text = formater.lexicon.base['input_error']

    if state_state == FSM_Admin_Order.change_comment:

        text += formater.lexicon.admin_order['input']['change_comment']
        keyboard = formater.common_keyboard(default_keyboard='change_comment',
                                            last_button='back')

    elif state_state == FSM_Admin_Order.input_amount:

        text += formater.lexicon.admin_order['input_amount']
        keyboard = formater.common_keyboard('zero_amount', 'back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out wrong_input_processing]', log_state_data, log_state_state,
          '\n')

    return msg


@router.callback_query(FSM_Admin_Order.change_order, F.data == 'save_order')
async def save_processing(callback: CallbackQuery, dbp: DataBaseProcessing,
                          state: FSMContext, formater: Formater,
                          mailer: Mailer):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start save_processing]', log_state_data, log_state_state, '\n')

    try:
        state_data = await state.get_data()
        to_change = state_data['to_change']
        stage_order = state_data['stage_order']
        order_id = stage_order[0][0]
        new_status = stage_order[0][1]
        old_status = state_data['case']

        if not to_change:
            await callback.answer(text=formater
                                  .lexicon.admin_order['no_changes'],
                                  show_alert=True)
            return None

        await dbp.update_order(to_change=to_change)

        if old_status == Status.NEW and new_status in (Status.ACCEPT,
                                                       Status.CANCELED_ADM):

            service_text = (formater.lexicon.admin_order['accepted']
                            .format(order_id=order_id, new_status=new_status))
            user_id = stage_order[0][6]
            destination = [user_id]

        await mailer.mailing(destination=destination, text=service_text)

        success_text = (formater.lexicon.admin_order['success']
                        .format(order_id=order_id))
        await callback.answer(text=success_text, show_alert=True)

        order_ids = await dbp.get_order_ids(case=old_status)

        text = formater.lexicon.user_order['statuses'][old_status]

        if len(order_ids) > 10:

            step = formater.lexicon.admin_order['orders_on_page']
            book = ceil(len(order_ids)/step)
            page = state_data.get('page', 1)
            page = page if page <= book else book
            low_page = page-1

            await state.update_data(page=page, book=book, order_ids=order_ids,
                                    case=old_status)

            order_slice = order_ids[low_page*step:page*step]

            raw_keyboard = await dbp.get_orders_kb(id_list=order_slice)

            keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard,
                                                     page=page,
                                                     book=book,
                                                     case=Role.ADMIN)
            text += formater.lexicon.man[Role.ADMIN][Window.ORDER_LIST]

        else:
            await state.update_data(order_ids=order_ids, case=old_status)

            raw_keyboard = await dbp.get_orders_kb(id_list=order_ids)

        keyboard = formater.to_orders_dynamic_kb(data=raw_keyboard,
                                                 case=Role.ADMIN,
                                                 widget=False)
        text += formater.lexicon.admin_order['short_man']

        new_state = getattr(FSM_Admin_Order, old_status)

        await callback.message.delete()
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
        await state.set_state(new_state)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out save_processing]', log_state_data, log_state_state, '\n')
    return msg
