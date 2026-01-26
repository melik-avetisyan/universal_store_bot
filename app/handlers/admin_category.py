import asyncio

from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Table, Role, Window, Entity
from app.filters.filters import RoleFilter, CategoryInputValidation
from app.fsm.fsm import FSM_Category, FSM_Product
from sqlalchemy.exc import IntegrityError

from config.log_config import console_handler
import logging


logger = logging.getLogger(__name__)
logger.addHandler(console_handler)
logger.setLevel(logging.INFO)

router = Router()
router.message.filter(RoleFilter(Role.ADMIN))
router.callback_query.filter(RoleFilter(Role.ADMIN))


@router.callback_query(StateFilter(default_state,
                                   FSM_Category.delete,
                                   FSM_Category.edit,
                                   FSM_Category.widget,
                                   FSM_Product.owerview),
                       F.data.in_(['back', 'save', 'admin_showcase']))
async def showcase_owerview(callback: CallbackQuery, state: FSMContext,
                            dbp: DataBaseProcessing, formater: Formater):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    if callback.data == 'save':

        state_data = await state.get_data()
        category = state_data.get(Entity.CATEGORY)

        if not category.get('name'):

            await callback.answer(text=formater.lexicon.category['alert'],
                                  show_alert=True)
            return None

        try:
            await dbp.recording(table=Table.CATEGORY, **category)
            await callback.answer(text=formater.lexicon.category['success'],
                                  show_alert=True)

        except IntegrityError:

            await callback.answer(text=formater.lexicon.category['wrong'],
                                  show_alert=True)
            return None

        except Exception as e:

            keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
            text = formater.lexicon.base['base_err']
            await callback.message.delete()
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)
            await state.clear()
            e.telegram_message = msg
            raise

    text = formater.lexicon.man[Role.ADMIN][Window.SHOWCASE]

    try:
        categories = await dbp.get_keyboard(table=Table.CATEGORY,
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

    keyboard = formater.dynamic_keyboard(data=categories,
                                         default_kb='category_control',
                                         last_button='to_main')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await state.clear()
    await state.set_state(FSM_Category.showcase)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Category.showcase, F.data.in_(['edit', 'delete']))
async def edit_or_del_order(callback: CallbackQuery, state: FSMContext,
                            formater: Formater, dbp: DataBaseProcessing):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    button = callback.data

    try:
        category_objects = await dbp.get_keyboard(table=Table.CATEGORY,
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

    keyboard = formater.dynamic_keyboard(data=category_objects,
                                         last_button='back',
                                         case=button)

    text = formater.lexicon.category[button]

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    state_from_data = getattr(FSM_Category, button)
    await state.set_state(state_from_data)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Category.delete)
async def delete_processing(callback: CallbackQuery, formater: Formater,
                            dbp: DataBaseProcessing, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    category_id = int(callback.data)

    try:
        await dbp.change_field_by_id(table=Table.CATEGORY,
                                     id=category_id,
                                     target_field='is_active',
                                     new_value=False)

        text = callback.message.text
        await asyncio.sleep(0.2)
        categories = await dbp.get_keyboard(table=Table.CATEGORY,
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

    keyboard = formater.dynamic_keyboard(data=categories,
                                         last_button='back',
                                         case='delete')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Category.edit)
@router.callback_query(StateFilter(FSM_Category.showcase,
                                   FSM_Category.name,
                                   FSM_Category.description,
                                   FSM_Category.link),
                       F.data.in_(['add', 'back']))
async def widget(callback: CallbackQuery, dbp: DataBaseProcessing,
                 state: FSMContext, formater: Formater):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_data = await state.get_data()
    state_state = await state.get_state()

    if state_state == FSM_Category.edit:

        category_id = int(callback.data)

        try:
            category_object = await dbp.get_instance(table=Table.CATEGORY,
                                                     id=category_id)
        except Exception as e:

            keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
            text = formater.lexicon.base['base_err']
            await callback.message.delete()
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)
            await state.clear()
            e.telegram_message = msg
            raise

        category = formater.to_dict(instance=category_object,
                                    template=Entity.CATEGORY)
    else:

        category = state_data.get(Entity.CATEGORY)

        if not category:
            category = {val: None for val in
                        formater.lexicon.templates[Entity.CATEGORY]}

    _category = category.copy()
    if desc := _category.get('description'):
        if len(desc) > 600:
            _category['description'] = desc[:600].rstrip() + '...'

    text = formater.lexicon.man[Role.ADMIN][Window.CATEGORY_FILL]
    text += formater.to_text(data=_category, template=Entity.CATEGORY,
                             role=Role.ADMIN)

    keyboard = formater.common_keyboard(default_keyboard='category_widget')

    link = category.get('link')

    if link:
        msg = await callback.message.answer_photo(
                                            photo=link,
                                            caption=text,
                                            reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await callback.message.delete()

    await state.update_data(category={**category})
    await state.set_state(FSM_Category.widget)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Category.widget)
async def widget_reaction(callback: CallbackQuery, formater: Formater,
                          state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    field = callback.data

    text = formater.lexicon.category['input'][field]
    keyboard = formater.common_keyboard(field, 'back')

    state_from_data = getattr(FSM_Category, field)

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    await state.set_state(state_from_data)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(StateFilter(FSM_Category.name,
                                   FSM_Category.description,
                                   FSM_Category.link))
async def del_category_field(callback: CallbackQuery, state: FSMContext,
                             formater: Formater):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    field = callback.data
    state_data = await state.get_data()
    category = state_data.get(Entity.CATEGORY)
    category[field] = None

    _category = category.copy()
    if desc := _category.get('description'):
        if len(desc) > 600:
            _category['description'] = desc[:600].rstrip() + '...'

    text = formater.lexicon.man[Role.ADMIN][Window.CATEGORY_FILL]
    text += formater.to_text(data=_category, template=Entity.CATEGORY,
                             role=Role.ADMIN)
    keyboard = formater.common_keyboard(default_keyboard='category_widget')
    link = category.get('link')

    if link:
        msg = await callback.message.answer_photo(photo=link,
                                                  caption=text,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)

    await callback.message.delete()
    await state.update_data(category={**category})
    await state.set_state(FSM_Category.widget)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.message(StateFilter(FSM_Category.name,
                            FSM_Category.description,
                            FSM_Category.link),
                CategoryInputValidation())
async def input_processing(message: Message, formater: Formater,
                           state: FSMContext, tail_cutter: TailCutter,
                           field: list[str]):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_data = await state.get_data()
    category = state_data.get(Entity.CATEGORY)
    category[field[0]] = field[1]

    _category = category.copy()
    if desc := _category.get('description'):
        if len(desc) > 600:
            _category['description'] = desc[:600].rstrip() + '...'

    text = formater.lexicon.man[Role.ADMIN][Window.CATEGORY_FILL]
    text += formater.to_text(data=_category, template=Entity.CATEGORY,
                             role=Role.ADMIN)
    keyboard = formater.common_keyboard(default_keyboard='category_widget')
    link = category.get('link')

    if link:
        msg = await message.answer_photo(photo=link,
                                         caption=text,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text,
                                   reply_markup=keyboard)

    await tail_cutter()
    await state.update_data(category={**category})
    await state.set_state(FSM_Category.widget)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.message(StateFilter(FSM_Category.name,
                            FSM_Category.description,
                            FSM_Category.link))
async def wrong_input_processing(message: Message, formater: Formater,
                                 state: FSMContext, tail_cutter: TailCutter):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_state = await state.get_state()
    field = state_state.split(':')[1]

    text = formater.lexicon.base['input_error']
    text += formater.lexicon.category['input'][field]
    keyboard = formater.common_keyboard(field, 'back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg
