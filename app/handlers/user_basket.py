from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.fsm.state import default_state

from app.filters.filters import ProfileInputValidation
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Table, Entity, Role, Status, Window
from app.fsm.fsm import FSM_User_Shopping, FSM_Basket
from app.middlewares.functions import TailCutter
from app.mailing.mailing import Mailer


router = Router()


@router.callback_query(FSM_Basket.choose_address)
@router.callback_query(StateFilter(default_state,
                                   FSM_User_Shopping.product,
                                   FSM_Basket.registration_address,
                                   FSM_Basket.registration_name,
                                   FSM_Basket.registration_phone,
                                   FSM_Basket.edit_choose,
                                   FSM_Basket.edit_carousel,
                                   FSM_Basket.comment_add),
                       F.data.in_(['basket', 'back', 'to_basket', 'comment']))
async def basket_owerview(callback: CallbackQuery, formater: Formater,
                          dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start basket_owerview', log_state_data, log_state_state)

    state_data = await state.get_data()

    tg_id = callback.from_user.id

    try:

        user_obj = await dbp.get_instance(table=Table.USER, tg_id=tg_id)
        user = formater.to_dict(instance=user_obj, template=Entity.U_SETTING)

        user_id = user['id']

        addresses = await dbp.get_keyboard(table=Table.ADDRESS,
                                           user_id=user_id,
                                           is_active=True)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    user_name = user.get('name', None)
    user_phone = user.get('phone', None)

    basket = state_data.get(Entity.BASKET, {})
    basket = {key: value for key, value in basket.items() if value[0] > 0}
    basket_text = formater.show_basket(basket=basket, verbose=True)

    if not user_name or not user_phone or not addresses:

        text = formater.lexicon.basket['registration']
        text += formater.lexicon.base['line2']
        text += basket_text
        keyboard = formater.common_keyboard(default_keyboard='basket_short')

    else:
        address_id = state_data.get('address_id', None)

        if callback.data.isdigit():
            address_id = int(callback.data)
            await state.update_data(address_id=address_id)

        if len(addresses) > 1 and not address_id:
            address_text = formater.lexicon.basket['choose_address']
        elif len(addresses) > 1 and address_id:
            print(addresses)
            address_text = [row[1] for row in addresses
                            if row[0] == address_id][0]
        elif len(addresses) == 1:
            address_text = addresses[0][1]
            await state.update_data(address_id=addresses[0][0])

        user_text = formater.to_text(data=user, template=Entity.U_SETTING,
                                     role=Role.USER)

        comment_text = state_data.get('comment', '-')

        if callback.data == 'comment':
            comment_text = '-'
            await state.update_data(comment='-')

        text = ''
        text += user_text
        text += formater.lexicon.base['line2']
        text += basket_text
        text += formater.lexicon.basket['comment']
        text += comment_text
        text += formater.lexicon.basket['address']
        text += address_text
        keyboard = formater.common_keyboard(default_keyboard='basket_control')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Basket.owerview)
    await state.update_data(carousel={}, basket={**basket})

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out basket_owerview', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_Basket.owerview, F.data == 'to_filling')
async def registration_reaction(callback: CallbackQuery, formater: Formater,
                                state: FSMContext, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start registration_reaction', log_state_data, log_state_state)

    tg_id = callback.from_user.id

    try:

        user_obj = await dbp.get_instance(table=Table.USER, tg_id=tg_id)
        user = formater.to_dict(instance=user_obj, template=Entity.U_SETTING)

        user_id = user['id']

        addresses = await dbp.get_keyboard(table=Table.ADDRESS,
                                           user_id=user_id,
                                           is_active=True)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    user_name = user.get('name', None)
    user_phone = user.get('phone', None)

    if not user_name:
        text = formater.lexicon.basket['input']['name']
        await state.set_state(FSM_Basket.registration_name)

    elif not user_phone:
        text = formater.lexicon.basket['input']['phone']
        await state.set_state(FSM_Basket.registration_phone)

    elif not addresses:
        text = formater.lexicon.basket['input']['add_address']
        await state.set_state(FSM_Basket.registration_address)

    keyboard = formater.common_keyboard('back')
    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out registration_reaction', log_state_data, log_state_state)

    return msg


@router.message(ProfileInputValidation(),
                StateFilter(FSM_Basket.registration_address,
                            FSM_Basket.registration_name,
                            FSM_Basket.registration_phone,
                            FSM_Basket.comment_add))
async def basket_input_processing(message: Message, dbp: DataBaseProcessing,
                                  formater: Formater, state: FSMContext,
                                  tail_cutter: TailCutter, field: list[str]):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start basket_input_processing', log_state_data, log_state_state)

    try:
        tg_id = message.from_user.id
        user_obj = await dbp.get_instance(table=Table.USER, tg_id=tg_id)
        user = formater.to_dict(instance=user_obj, template=Entity.U_SETTING)

        user_id = user['id']

        if field[0] in (['phone', 'name']):
            await dbp.change_field_by_id(table=Table.USER, id=user_id,
                                         target_field=field[0],
                                         new_value=field[1],
                                         instance=user_obj)
            user[field[0]] = field[1]

        elif field[0] == 'add_address':
            address_obj = await dbp.recording(table=Table.ADDRESS,
                                              user_id=user_id, name=field[1])

            address_id = getattr(address_obj, 'id')
            await state.update_data(address_id=address_id)

        else:

            await state.update_data(comment=field[1])

        user_name = user.get('name', None)
        user_phone = user.get('phone', None)

        addresses = await dbp.get_keyboard(table=Table.ADDRESS,
                                           user_id=user_id,
                                           is_active=True)

        keyboard = formater.common_keyboard('back')

        if not user_name:
            text = formater.lexicon.basket['input']['name']
            await state.set_state(FSM_Basket.registration_name)

        elif not user_phone:
            text = formater.lexicon.basket['input']['phone']
            await state.set_state(FSM_Basket.registration_phone)

        elif not addresses:
            text = formater.lexicon.basket['input']['add_address']
            await state.set_state(FSM_Basket.registration_address)

        else:
            state_data = await state.get_data()

            basket = state_data.get(Entity.BASKET, {})
            basket_text = formater.show_basket(basket=basket, verbose=True)
            address_id = state_data.get('address_id', None)

            if len(addresses) > 1 and not address_id:
                address_text = formater.lexicon.basket['choose_address']
            elif len(addresses) > 1 and address_id:
                address_text = [row[1] for row in addresses
                                if row[0] == address_id][0]
            elif len(addresses) == 1:
                address_text = addresses[0][1]

            user_text = formater.to_text(data=user, template=Entity.U_SETTING,
                                         role=Role.USER)

            comment_text = state_data.get('comment', '-')

            text = ''
            text += user_text
            text += formater.lexicon.base['line2']
            text += basket_text
            text += formater.lexicon.basket['comment']
            text += comment_text
            text += formater.lexicon.basket['address']
            text += address_text
            keyboard = formater.common_keyboard(
                default_keyboard='basket_control')

            await state.set_state(FSM_Basket.owerview)

        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out basket_input_processing', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_Basket.owerview, F.data == 'add_comment')
async def comment_reaction(callback: CallbackQuery, state: FSMContext,
                           formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start comment_reaction', log_state_data, log_state_state)

    text = formater.lexicon.basket['input']['comment']
    keyboard = formater.common_keyboard('comment', 'back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Basket.comment_add)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out comment_reaction', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_Basket.owerview, F.data == 'address')
async def address_choose_reaction(callback: CallbackQuery, formater: Formater,
                                  dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start address_choose_reaction', log_state_data, log_state_state)

    tg_id = int(callback.from_user.id)

    try:

        user_id = await dbp.get_instance(table=Table.USER, target_field='id',
                                         tg_id=tg_id)
        addresses = await dbp.get_keyboard(table=Table.ADDRESS,
                                           user_id=user_id,
                                           is_active=True)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    keyboard = formater.dynamic_keyboard(data=addresses, last_button='back')
    text = formater.lexicon.basket['choose_address']

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Basket.choose_address)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out address_choose_reaction', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_Basket.owerview, F.data == 'edit')
async def edit_choose(callback: CallbackQuery, formater: Formater,
                      state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start edit_choose', log_state_data, log_state_state)

    state_data = await state.get_data()
    basket = state_data.get(Entity.BASKET)

    if not basket:
        await callback.answer(text=formater.lexicon.basket['alert']['empty'],
                              show_alert=True)
        return None

    basket_dynamic = [(key, value[1]) for key, value in basket.items()]
    keyboard = formater.dynamic_keyboard(data=basket_dynamic,
                                         last_button='back', case='edit')
    text = formater.lexicon.basket['choose_to_edit']

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Basket.edit_choose)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out edit_choose', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_Basket.edit_choose)
async def carousel_prepare(callback: CallbackQuery, dbp: DataBaseProcessing,
                           formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start carousel_prepare', log_state_data, log_state_state)

    state_data = await state.get_data()
    basket = state_data[Entity.BASKET]

    current_id_str = callback.data
    current_id = int(callback.data)
    identity_map = [int(key) for key in basket]
    current_index = identity_map.index(current_id)

    carousel = {}
    carousel['identity_map'] = identity_map
    carousel['current_index'] = current_index

    try:

        product_obj = await dbp.get_instance(table=Table.PRODUCT,
                                             id=current_id)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    product = formater.to_dict(instance=product_obj, template=Entity.PRODUCT)
    text = formater.to_text(data=product, template=Entity.PRODUCT,
                            role=Role.USER)

    position = basket[current_id_str]

    keyboard = formater.carousel_kb(amount=position[0],
                                    unit=position[3],
                                    current_index=current_index,
                                    length=len(identity_map))

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.update_data(carousel={**carousel})
    await state.set_state(FSM_Basket.edit_carousel)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out carousel_prepare', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_Basket.edit_carousel)
async def carousel_reaction(callback: CallbackQuery, state: FSMContext,
                            formater: Formater, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start carousel_reaction', log_state_data, log_state_state)

    if callback.data in (['amount', 'product_counter']):
        await callback.answer()
        return None

    state_data = await state.get_data()
    basket = state_data[Entity.BASKET]
    carousel = state_data[Entity.CAROUSEL]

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

        product_obj = await dbp.get_instance(table=Table.PRODUCT,
                                             id=current_id)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    product = formater.to_dict(instance=product_obj, template=Entity.PRODUCT)
    text = formater.to_text(data=product, template=Entity.PRODUCT,
                            role=Role.USER)

    position = basket[current_id_str]

    if callback.data == 'plus':

        position[0] = round(position[0] + product['step'], 1)
        basket[current_id_str] = position

    if callback.data == 'minus':

        position[0] = round(max(position[0] - product['step'], 0.0), 1)
        basket[current_id_str] = position

    keyboard = formater.carousel_kb(amount=position[0],
                                    unit=position[3],
                                    current_index=current_index,
                                    length=len(identity_map))

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.update_data(carousel={**carousel}, basket={**basket})

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out carousel_reaction', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_Basket.owerview, F.data == 'send_order')
async def save_processing(callback: CallbackQuery, state: FSMContext,
                          dbp: DataBaseProcessing, formater: Formater,
                          mailer: Mailer):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start save_processing', log_state_data, log_state_state)

    try:

        state_data = await state.get_data()
        address_id = state_data.get('address_id')
        basket = state_data.get(Entity.BASKET)
        tg_id = int(callback.from_user.id)

        user_id = await dbp.get_instance(table=Table.USER,
                                         target_field='id',
                                         tg_id=tg_id)

        if not address_id:
            await callback.answer(text=formater.lexicon
                                  .basket['alert']['address'],
                                  show_alert=True)
            return None

        if not basket:
            await callback.answer(text=formater.lexicon
                                  .basket['alert']['empty'],
                                  show_alert=True)
            return None

        comment = state_data.get('comment')

        order = await dbp.recording(table=Table.ORDER,
                                    address_id=address_id,
                                    user_id=user_id,
                                    user_comment=comment,
                                    status=Status.NEW.value)

        order_id = order.id
        sale_list = formater.to_sale_table(basket, order_id)

        await dbp.add_many(table=Table.SALE, data=sale_list)

        admins = await dbp.get_admins()
        service_text = formater.lexicon.basket['new_order']
        await mailer.mailing(destination=admins, text=service_text)

        alert = (formater.lexicon.user_order['success']
                 .format(order_id=order_id))
        await callback.answer(text=alert, show_alert=True)

        window_object = await dbp.get_instance(table=Table.SETTING,
                                               name='start')

        text, link = formater.user_setting_text(instance=window_object,
                                                window=Window.START)

        keyboard = formater.common_keyboard(default_keyboard='user')

        await callback.message.delete()

        if link:
            msg = await callback.message.answer_photo(photo=link,
                                                      caption=text,
                                                      reply_markup=keyboard)
        else:
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)
        await state.clear()

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out save_processing', log_state_data, log_state_state)

    return msg
