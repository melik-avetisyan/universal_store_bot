from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Role, Window, Table
from app.filters.filters import TextLinkValidation, RoleFilter  # , AdminFilter
from app.fsm.fsm import FSM_Admin_Mailing
from app.mailing.mailing import Mailer


router = Router()
router.message.filter(RoleFilter(Role.ADMIN))
router.callback_query.filter(RoleFilter(Role.ADMIN))

# router.message.filter(AdminFilter())
# router.callback_query.filter(AdminFilter())


@router.callback_query(StateFilter(default_state,
                                   FSM_Admin_Mailing.input),
                       F.data.in_(['mailing', 'back',
                                   'mailing_description', 'del_photo']))
async def mailing_owerview(callback: CallbackQuery, dbp: DataBaseProcessing,
                           formater: Formater, state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start mailing_owerview]', log_state_data, log_state_state, '\n')

    state_data = await state.get_data()
    mailing_data = state_data.get('mailing_data', None)
    active_users_lst = state_data.get('active_users_lst', None)

    if mailing_data is None:
        mailing_data = formater.lexicon.templates['mailing']

    if active_users_lst is None:

        try:
            active_users_lst = await dbp.get_keyboard(table=Table.USER,
                                                      custom_columns=['tg_id'],
                                                      is_active=True)
        except Exception as e:

            keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
            text = formater.lexicon.base['base_err']
            await callback.message.delete()
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)
            await state.clear()
            e.telegram_message = msg
            raise

        active_users_lst = [int(row[0]) for row in active_users_lst]

    field = callback.data

    if field == 'mailing_description':
        mailing_data['description'] = None
    else:
        mailing_data['link'] = None

    active_users = len(active_users_lst)

    mailing_text, link = mailing_data.values()

    mailing_text = (mailing_text if mailing_text else
                    formater.lexicon.admin_mailing['mailing_text'])

    text = mailing_text + '\n'
    text += formater.lexicon.base['line1']
    text += (formater.lexicon.man[Role.ADMIN][Window.MAILING]
             .format(user_count=active_users))

    keyboard = formater.common_keyboard(default_keyboard='mailing_main',
                                        last_button='to_main')

    if link:
        msg = await callback.message.answer_photo(
                                            photo=link,
                                            caption=text,
                                            reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await callback.message.delete()
    await state.set_state(FSM_Admin_Mailing.owerview)
    await state.update_data(mailing_data={**mailing_data},
                            active_users_lst=active_users_lst)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out mailing_owerview]', log_state_data, log_state_state, '\n')

    return msg


@router.callback_query(FSM_Admin_Mailing.owerview,
                       F.data.in_(['description', 'link']))
async def input_prepare(callback: CallbackQuery, formater: Formater,
                        state: FSMContext):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start input_prepare]', log_state_data, log_state_state, '\n')

    field = callback.data
    await state.update_data(field=field)

    text = formater.lexicon.admin_mailing['input'][field]

    if field == 'description':
        keyboard = formater.common_keyboard('mailing_description', 'back')
    else:
        keyboard = formater.common_keyboard('del_photo', 'back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.set_state(FSM_Admin_Mailing.input)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out input_prepare]', log_state_data, log_state_state, '\n')

    return msg


@router.message(FSM_Admin_Mailing.input, TextLinkValidation())
async def input_processing(message: Message, formater: Formater,
                           state: FSMContext, tail_cutter: TailCutter,
                           result: str):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start input_processing]', log_state_data, log_state_state, '\n')

    state_data = await state.get_data()
    field = state_data['field']
    mailing_data = state_data['mailing_data']
    active_users_lst = state_data['active_users_lst']

    mailing_data[field] = result

    active_users = len(active_users_lst)

    mailing_text = mailing_data['description']

    mailing_text = (mailing_text if mailing_text else
                    formater.lexicon.admin_mailing['mailing_text'])

    text = mailing_text + '\n'
    text += formater.lexicon.base['line1']
    text += (formater.lexicon.man[Role.ADMIN][Window.MAILING]
             .format(user_count=active_users))

    keyboard = formater.common_keyboard(default_keyboard='mailing_main',
                                        last_button='to_main')

    link = mailing_data['link']

    if link:
        msg = await message.answer_photo(photo=link,
                                         caption=text,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text, reply_markup=keyboard)

    await tail_cutter()
    await state.set_state(FSM_Admin_Mailing.owerview)
    await state.update_data(mailing_data={**mailing_data})

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out input_processing]', log_state_data, log_state_state, '\n')
    return msg


@router.message(FSM_Admin_Mailing.input)
async def wrong_input_processing(message: Message, state: FSMContext,
                                 tail_cutter: TailCutter, formater: Formater):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start wrong_input_processing]', log_state_data, log_state_state,
          '\n')

    state_data = await state.get_data()
    field = state_data['field']

    text = formater.lexicon.base['input_error']
    text += formater.lexicon.admin_mailing['input'][field]

    if field == 'description':
        keyboard = formater.common_keyboard('mailing_description', 'back')
    else:
        keyboard = formater.common_keyboard('del_photo', 'back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out wrong_input_processing]', log_state_data, log_state_state,
          '\n')

    return msg


@router.callback_query(FSM_Admin_Mailing.owerview,
                       F.data == 'start')
async def start_mailing(callback: CallbackQuery, state: FSMContext,
                        formater: Formater, mailer: Mailer,
                        dbp: DataBaseProcessing):

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[start start_mailing]', log_state_data, log_state_state, '\n')

    state_data = await state.get_data()
    addressee = state_data['active_users_lst']
    text, link = state_data['mailing_data'].values()

    mailing_data = formater.lexicon.templates['mailing']
    await state.update_data(mailing_data={**mailing_data})

    if not text and not link:
        mailing_alert = formater.lexicon.admin_mailing['wrong_alert']
        await callback.answer(text=mailing_alert, show_alert=True)
        return None

    try:

        bad, good = await mailer.mailing(destination=addressee,
                                         text=text,
                                         photo=link)
        mailing_alert = formater.lexicon.admin_mailing['service_alert']
        await callback.answer(text=mailing_alert, show_alert=True)

        bad_count = len(bad)
        good_count = len(good)
        report_text = (formater.lexicon.admin_mailing['report']
                       .format(good=good_count, bad=bad_count))

        admins = await dbp.get_admins()
        await mailer.mailing(destination=admins, text=report_text)

    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    active_users = len(addressee)

    mailing_text, link = mailing_data.values()

    mailing_text = (mailing_text if mailing_text else
                    formater.lexicon.admin_mailing['mailing_text'])

    text = mailing_text + '\n'
    text += formater.lexicon.base['line1']
    text += (formater.lexicon.man[Role.ADMIN][Window.MAILING]
             .format(user_count=active_users))

    keyboard = formater.common_keyboard(default_keyboard='mailing_main',
                                        last_button='to_main')

    msg = await callback.message.edit_text(text=text, reply_markup=keyboard)

    await state.set_state(FSM_Admin_Mailing.owerview)

    log_state_data = await state.get_data()
    log_state_state = await state.get_state()
    print('[out start_mailing]', log_state_data, log_state_state, '\n')

    return msg
