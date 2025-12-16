from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Role, Window, Table
from app.filters.filters import RoleFilter, TextLinkValidation
from app.fsm.fsm import FSM_Admin_Setting


router = Router()
router.message.filter(RoleFilter(Role.ADMIN))
router.callback_query.filter(RoleFilter(Role.ADMIN))


@router.callback_query(StateFilter(default_state,
                                   FSM_Admin_Setting.showcase,
                                   FSM_Admin_Setting.start),
                       F.data.in_(['admin_setting', 'back']))
async def admin_setting_owerview(callback: CallbackQuery, state: FSMContext,
                                 dbp: DataBaseProcessing, formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start admin_setting_owerview]', log_state_data, log_state_state,
          '\n')

    try:
        admins = await dbp.get_admins()

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    admins_str = (str(id) for id in admins)
    admin_text = '-' if not admins else '\n'.join(admins_str)

    text = (formater.lexicon.admin_setting['admin_list']
            .format(admin_text=admin_text))
    text += formater.lexicon.man[Role.ADMIN][Window.SETTING]
    keyboard = formater.common_keyboard(default_keyboard='admin_setting')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.clear()
    await state.set_state(FSM_Admin_Setting.owerview)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out admin_setting_owerview]', log_state_data, log_state_state,
          '\n')

    return msg


@router.callback_query(StateFilter(FSM_Admin_Setting.owerview,
                                   FSM_Admin_Setting.input),
                       F.data.in_(['start', 'showcase', 'back']))
async def show_window(callback: CallbackQuery, dbp: DataBaseProcessing,
                      formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start show_window]', log_state_data, log_state_state, '\n')

    state_date = await state.get_data()

    if callback.data == 'back':
        window = state_date['window']
    else:
        window = callback.data
        await state.update_data(window=window)

    try:
        window_obj = await dbp.get_instance(table=Table.SETTING,
                                            name=window)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    text, link = formater.user_setting_text(instance=window_obj,
                                            window=window)
    keyboard = formater.common_keyboard(default_keyboard='window_control',
                                        last_button='back')

    if link:
        msg = await callback.message.answer_photo(
                                            photo=link,
                                            caption=text,
                                            reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await callback.message.delete()

    new_state = getattr(FSM_Admin_Setting, window)
    await state.set_state(new_state)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out show_window]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(StateFilter(FSM_Admin_Setting.start,
                                   FSM_Admin_Setting.showcase),
                       F.data.in_(['description', 'link']))
async def window_processing(callback: CallbackQuery, formater: Formater,
                            state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start window_processing]', log_state_data, log_state_state,
          '\n')

    field = callback.data
    await state.update_data(field=field)

    text = formater.lexicon.admin_setting['input'][field]

    if field == 'description':
        keyboard = formater.common_keyboard('standart_text', 'back')
    else:
        keyboard = formater.common_keyboard('del_photo', 'back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Admin_Setting.input)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out window_processing]', log_state_data, log_state_state,
          '\n')

    return msg


@router.callback_query(FSM_Admin_Setting.input)
async def del_pocessing(callback: CallbackQuery, dbp: DataBaseProcessing,
                        formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start del_pocessing]', log_state_data, log_state_state, '\n')

    state_data = await state.get_data()

    window = state_data['window']
    field = state_data['field']

    try:
        window_obj = await dbp.get_instance(table=Table.SETTING, name=window)

        if window_obj:
            setattr(window_obj, field, None)
            window_obj = await dbp.recording(instance=window_obj)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    text, link = formater.user_setting_text(instance=window_obj,
                                            window=window)
    keyboard = formater.common_keyboard(default_keyboard='window_control',
                                        last_button='back')
    new_state = getattr(FSM_Admin_Setting, window)

    if link:
        msg = await callback.message.answer_photo(caption=text,
                                                  photo=link,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)

    await callback.message.delete()
    await state.set_state(new_state)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out del_pocessing]', log_state_data, log_state_state, '\n')

    return msg


@router.message(FSM_Admin_Setting.input, TextLinkValidation())
async def input_processing(message: Message, dbp: DataBaseProcessing,
                           formater: Formater, state: FSMContext,
                           tail_cutter: TailCutter, result: str):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start input_processing]', log_state_data, log_state_state, '\n')

    state_data = await state.get_data()

    window = state_data['window']
    field = state_data['field']
    value = result

    try:

        window_obj = await dbp.get_instance(table=Table.SETTING, name=window)

        if window_obj:

            setattr(window_obj, field, value)
            window_obj = await dbp.recording(instance=window_obj)

        else:

            obj_data = {}
            obj_data[field] = value
            window_obj = await dbp.recording(table=Table.SETTING,
                                             name=window,
                                             **obj_data)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    text, link = formater.user_setting_text(instance=window_obj,
                                            window=window)
    keyboard = formater.common_keyboard(default_keyboard='window_control',
                                        last_button='back')
    new_state = getattr(FSM_Admin_Setting, window)

    if link:
        msg = await message.answer_photo(caption=text, photo=link,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text, reply_markup=keyboard)

    await tail_cutter()
    await state.set_state(new_state)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out input_processing]', log_state_data, log_state_state, '\n')

    return msg


@router.message(FSM_Admin_Setting.input)
async def wrong_input_processing(message: Message, state: FSMContext,
                                 tail_cutter: TailCutter, formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start wrong_input_processing]', log_state_data, log_state_state,
          '\n')

    state_data = await state.get_data()
    field = state_data['field']

    text = formater.lexicon.base['input_error']
    text += formater.lexicon.admin_setting['input'][field]

    if field == 'description':
        keyboard = formater.common_keyboard('standart_text', 'back')
    else:
        keyboard = formater.common_keyboard('del_photo', 'back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out wrong_input_processing]', log_state_data, log_state_state,
          '\n')

    return msg


@router.callback_query(FSM_Admin_Setting.owerview,
                       F.data == 'change_admin')
async def admin_change(callback: CallbackQuery, state: FSMContext,
                       formater: Formater, dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start admin_change]', log_state_data, log_state_state, '\n')

    try:
        admins = await dbp.get_admins()

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    admins_str = (str(id) for id in admins)
    admin_list = '-' if not admins else '\n'.join(admins_str)

    text = (formater.lexicon.admin_setting['admin_text']
            .format(admin_text=admin_list))

    keyboard = formater.reply_keyboard()

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Admin_Setting.admin)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start admin_change]', log_state_data, log_state_state, '\n')

    return msg


@router.message(F.user_shared)
async def process_user_shared(message: Message, dbp: DataBaseProcessing,
                              formater: Formater, tail_cutter: TailCutter,
                              state: FSMContext):
    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start process_user_shared]', log_state_data, log_state_state, '\n')

    request_id = message.user_shared.request_id
    user_id = message.user_shared.user_id

    try:

        if request_id == 42:

            await dbp.recording(table=Table.ADMIN, tg_id=user_id)
        else:
            await dbp.deletion(table=Table.ADMIN, tg_id=user_id)

        admins = await dbp.get_admins()

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    admins_str = (str(id) for id in admins)
    admin_list = '-' if not admins else '\n'.join(admins_str)

    text = (formater.lexicon.admin_setting['admin_text']
            .format(admin_text=admin_list))

    keyboard = formater.reply_keyboard()

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out process_user_shared]', log_state_data, log_state_state, '\n')

    return msg


@router.message(F.text == 'назад', FSM_Admin_Setting.admin)
async def a_setting_owerview(message: Message, formater: Formater,
                             state: FSMContext, dbp: DataBaseProcessing,
                             tail_cutter: TailCutter):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start a_setting_owerview]', log_state_data, log_state_state,
          '\n')
    try:

        admins = await dbp.get_admins()

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await tail_cutter()
        msg = await message.answer(text=text, reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise e

    admins_str = (str(id) for id in admins)
    admin_text = '-' if not admins else '\n'.join(admins_str)

    text = (formater.lexicon.admin_setting['admin_list']
            .format(admin_text=admin_text))
    text += formater.lexicon.man[Role.ADMIN][Window.SETTING]
    keyboard = formater.common_keyboard(default_keyboard='admin_setting')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)
    await state.clear()
    await state.set_state(FSM_Admin_Setting.owerview)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out a_setting_owerview]', log_state_data, log_state_state,
          '\n')

    return msg
