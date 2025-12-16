import asyncio

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.fsm.state import default_state

from app.filters.filters import ProfileInputValidation
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.handlers.admin_category import Table, Window, Entity, Role
from app.fsm.fsm import FSM_User_Setting
from app.middlewares.functions import TailCutter

from sqlalchemy.exc import IntegrityError


router = Router()


@router.callback_query(StateFilter(default_state,
                                   FSM_User_Setting.profile,
                                   FSM_User_Setting.addresses),
                       F.data.in_(['user_setting', 'back']))
async def main_setting(callback: CallbackQuery, formater: Formater,
                       state: FSMContext, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start main_setting', log_state_data, log_state_state)

    tg_id = callback.from_user.id

    try:

        user_obj = await dbp.get_instance(table=Table.USER, tg_id=tg_id)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    user = formater.to_dict(instance=user_obj, template=Entity.U_SETTING)

    text = formater.to_text(data=user, template=Entity.U_SETTING,
                            role=Role.ADMIN)
    text += formater.lexicon.man[Role.USER][Window.SETTING]
    keyboard = formater.common_keyboard(default_keyboard='user_setting')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.update_data(user_id=user['id'])
    await state.set_state(FSM_User_Setting.main)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out main_setting', log_state_data, log_state_state)

    return msg


@router.callback_query(StateFilter(FSM_User_Setting.main,
                                   FSM_User_Setting.edit_name,
                                   FSM_User_Setting.edit_phone),
                       F.data.in_(['edit_profile', 'back']))
async def profile_owerview(callback: CallbackQuery, state: FSMContext,
                           dbp: DataBaseProcessing, formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start profile_owerview', log_state_data, log_state_state)

    tg_id = callback.from_user.id

    try:

        user_obj = await dbp.get_instance(table=Table.USER, tg_id=tg_id)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    user = formater.to_dict(instance=user_obj, template=Entity.U_SETTING)

    text = formater.to_text(data=user, template=Entity.U_SETTING,
                            role=Role.ADMIN)
    keyboard = formater.common_keyboard(default_keyboard='profile',
                                        last_button='back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_User_Setting.profile)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out profile_owerview', log_state_data, log_state_state)
    return msg


@router.callback_query(FSM_User_Setting.profile)
async def profile_reaction(callback: CallbackQuery, state: FSMContext,
                           formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start profile_reaction', log_state_data, log_state_state)

    field = callback.data
    text = formater.lexicon.user_setting['input'][field]
    new_state = getattr(FSM_User_Setting, field)
    keyboard = formater.common_keyboard('back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(new_state)

    log_state = await state.get_data()
    log_state_state = await state.get_state()
    print('out profile_reaction', log_state, log_state_state)

    return msg


@router.message(StateFilter(FSM_User_Setting.edit_name,
                            FSM_User_Setting.edit_phone),
                ProfileInputValidation())
async def profile_input_processing(message: Message, dbp: DataBaseProcessing,
                                   formater: Formater, state: FSMContext,
                                   tail_cutter: TailCutter,
                                   field: list[str]):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start input_processing', log_state_data, log_state_state)

    tg_id = message.from_user.id

    try:

        user_obj = await dbp.get_instance(table=Table.USER, tg_id=tg_id)
        user_id = getattr(user_obj, 'id')

        await dbp.change_field_by_id(table=Table.USER, id=user_id,
                                     target_field=field[0], new_value=field[1])
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    user = formater.to_dict(instance=user_obj, template=Entity.U_SETTING)
    user[field[0]] = field[1]
    text = formater.to_text(data=user, template=Entity.U_SETTING,
                            role=Role.ADMIN)

    keyboard = formater.common_keyboard(default_keyboard='profile',
                                        last_button='back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_User_Setting.profile)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out input_processing', log_state_data, log_state_state)
    return msg


@router.callback_query(StateFilter(FSM_User_Setting.main,
                                   FSM_User_Setting.add_address,
                                   FSM_User_Setting.edit_address,
                                   FSM_User_Setting.delete_address),
                       F.data.in_(['addresses', 'back']))
async def addresses_owerview(callback: CallbackQuery, formater: Formater,
                             dbp: DataBaseProcessing, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start addresses_owerview', log_state_data, log_state_state)

    state_data = await state.get_data()
    user_id = state_data['user_id']

    try:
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

    text = formater.show_addresses(data=addresses)
    keyboard = formater.common_keyboard(default_keyboard='address_setting',
                                        last_button='back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_User_Setting.addresses)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out addresses_owerview', log_state_data, log_state_state)

    return msg


@router.callback_query(FSM_User_Setting.addresses,
                       F.data == 'delete_address')
async def delete_reaction(callback: CallbackQuery, dbp: DataBaseProcessing,
                          formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start delete_reaction', log_state_data, log_state_state)

    state_data = await state.get_data()
    user_id = state_data['user_id']

    try:
        addresses_objs = await dbp.get_keyboard(table=Table.ADDRESS,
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

    keyboard = formater.dynamic_keyboard(data=addresses_objs,
                                         last_button='back',
                                         case='delete')

    text = formater.lexicon.user_setting['delete_address']

    await callback.message.delete()
    msg = callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_User_Setting.delete_address)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out delete_reaction', log_state_data, log_state_state)
    return msg


@router.callback_query(FSM_User_Setting.delete_address)
async def delete_processing(callback: CallbackQuery, dbp: DataBaseProcessing,
                            formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start delete_processing', log_state_data, log_state_state)

    address_id = int(callback.data)

    try:
        await dbp.change_field_by_id(table=Table.ADDRESS, id=address_id,
                                     target_field='is_active', new_value=False)

        state_data = await state.get_data()
        user_id = state_data['user_id']

        addresses_objs = await dbp.get_keyboard(table=Table.ADDRESS,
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

    keyboard = formater.dynamic_keyboard(data=addresses_objs,
                                         last_button='back',
                                         case='delete')

    text = formater.lexicon.user_setting['delete_address']

    await callback.message.delete()
    msg = callback.message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out delete_processing', log_state_data, log_state_state)

    return msg


@router.callback_query(StateFilter(FSM_User_Setting.addresses,
                                   FSM_User_Setting.add_edit_address),
                       F.data.in_(['edit_address', 'back']))
async def edit_reaction(callback: CallbackQuery, dbp: DataBaseProcessing,
                        formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start edit_reaction', log_state_data, log_state_state)

    state_data = await state.get_data()
    user_id = state_data['user_id']

    try:
        addresses_objs = await dbp.get_keyboard(table=Table.ADDRESS,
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

    keyboard = formater.dynamic_keyboard(data=addresses_objs,
                                         last_button='back',
                                         case='edit')

    text = formater.lexicon.user_setting['edit_address']

    await callback.message.delete()
    msg = callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_User_Setting.edit_address)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out edit_reaction', log_state_data, log_state_state)
    return msg


@router.callback_query(FSM_User_Setting.edit_address)
@router.callback_query(FSM_User_Setting.addresses, F.data == 'add_address')
async def add_address_reaction(callback: CallbackQuery, formater: Formater,
                               state: FSMContext, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start add_address_reaction', log_state_data, log_state_state)

    if callback.data == 'add_address':

        text = formater.lexicon.user_setting['input'][callback.data]
        await state.set_state(FSM_User_Setting.add_address)

    else:

        address_id = int(callback.data)

        try:
            address = await dbp.get_instance(table=Table.ADDRESS,
                                             target_field='name',
                                             id=address_id)
        except Exception as e:

            keyboard = formater.common_keyboard(default_keyboard=Role.USER)
            text = formater.lexicon.base['base_err']
            await callback.message.delete()
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)
            await state.clear()
            e.telegram_message = msg
            raise e

        text = address + formater.lexicon.user_setting['input']['edit_address']

        await state.update_data(address_id=address_id)
        await state.set_state(FSM_User_Setting.add_edit_address)

    keyboard = formater.common_keyboard('back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out add_address_reaction', log_state_data, log_state_state)
    return msg


@router.message(StateFilter(FSM_User_Setting.add_address,
                            FSM_User_Setting.add_edit_address),
                ProfileInputValidation())
async def address_input_processing(message: Message, dbp: DataBaseProcessing,
                                   formater: Formater, state: FSMContext,
                                   tail_cutter: TailCutter,
                                   field: list[str]):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start address_input_processing', log_state_data, log_state_state)

    state_data = await state.get_data()
    state_state = await state.get_state()
    state_str = state_state.split(':')[1]
    user_id = state_data['user_id']
    address = field[1]

    try:
        if state_str == 'add_address':
            await dbp.recording(table=Table.ADDRESS,
                                user_id=user_id, name=address)
        else:
            address_id = state_data['address_id']
            await dbp.change_field_by_id(table=Table.ADDRESS,
                                         id=address_id,
                                         target_field='name',
                                         new_value=address)

        await asyncio.sleep(0.2)
        addresses = await dbp.get_keyboard(table=Table.ADDRESS,
                                           user_id=user_id,
                                           is_active=True)

    except IntegrityError:

        text = (formater.lexicon.user_setting['address_wrong'] +
                formater.lexicon.user_setting['input']['add_address'])
        keyboard = formater.common_keyboard('back')
        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)

        log_state_data = await state.get_data()
        log_state_state = await state.get_state()
        print('out from integrity err address_input_processing',
              log_state_data, log_state_state, '\n')

        return msg

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.USER)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    text = formater.show_addresses(data=addresses)
    keyboard = formater.common_keyboard(default_keyboard='address_setting',
                                        last_button='back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_User_Setting.addresses)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out address_input_processing', log_state_data, log_state_state)

    return msg


@router.message(StateFilter(FSM_User_Setting.edit_name,
                            FSM_User_Setting.add_edit_address,
                            FSM_User_Setting.edit_phone,
                            FSM_User_Setting.add_address))
async def profile_wrong_input_processing(message: Message, state: FSMContext,
                                         formater: Formater,
                                         tail_cutter: TailCutter):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('start wrong_input_processing', log_state_data, log_state_state)

    text = formater.lexicon.base['input_error']
    text += formater.lexicon.user_setting['input']['add_address']
    keyboard = formater.common_keyboard('back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('out wrong_input_processing', log_state_data, log_state_state)

    return msg
