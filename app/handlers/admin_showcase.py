from aiogram import Router, F
from aiogram.filters import StateFilter, or_f
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Table, Role, Window
from app.filters.filters import UserRoleFilter, CategoryInputValidation
from app.fsm.fsm import FSM_Category
from sqlalchemy.exc import (
    OperationalError, IntegrityError, TimeoutError
)


router = Router()
router.message.filter(UserRoleFilter(Role.ADMIN))
router.callback_query.filter(UserRoleFilter(Role.ADMIN))


@router.callback_query(StateFilter(default_state,
                                   FSM_Category.delete,
                                   FSM_Category.edit,
                                   FSM_Category.widget),
                       or_f(F.data == 'back',
                            F.data == 'save',
                            F.data == 'showcase'))
async def showcase_owerview(callback: CallbackQuery, state: FSMContext,
                            dbp: DataBaseProcessing, formater: Formater):

    if callback.data == 'save':

        state_data = await state.get_data()
        category = state_data.get(Window.CATEGORY)

        if not category.get('name'):
            await callback.answer(text=formater.lexicon.category['alert'],
                                  show_alert=True)
            return None

        try:

            await dbp.recording(table=Window.CATEGORY, **category)

        except IntegrityError as e:
            print(str(e), 'hello form showcase_owerview')
            await callback.answer(text=formater.lexicon.category['wrong'],
                                  show_alert=True)
            return None

        except (OperationalError, TimeoutError, ConnectionError) as e:
            print(str(e), 'hello form showcase_owerview')
            await callback.answer(text=formater.lexicon.base['db_err'],
                                  show_alert=True)
            return None

        except Exception:
            await callback.answer(text=formater.lexicon.base['base_err'],
                                  show_alert=True)
            raise

    text = formater.lexicon.man[Window.SHOWCASE]

    categories = await dbp.get_keyboard(table=Table.CATEGORY)
    keyboard = formater.dynamic_keyboard(data=categories,
                                         default_kb='category_control')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    await state.clear()
    await state.set_state(FSM_Category.showcase)
    return msg


@router.callback_query(StateFilter(FSM_Category.showcase),
                       or_f(F.data == 'edit', F.data == 'delete'))
async def edit_or_del_order(callback: CallbackQuery, state: FSMContext,
                            formater: Formater, dbp: DataBaseProcessing):

    event = callback.data
    categories = await dbp.get_keyboard(table=Table.CATEGORY)
    keyboard = formater.dynamic_keyboard(data=categories,
                                         last_button='back',
                                         case=event)

    text = formater.lexicon.category[event]

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    state_from_data = getattr(FSM_Category, event)
    await state.set_state(state_from_data)
    return msg


@router.callback_query(StateFilter(FSM_Category.delete))
async def delete_processing(callback: CallbackQuery, formater: Formater,
                            dbp: DataBaseProcessing):

    category_id = int(callback.data)

    try:
        await dbp.deletion(table=Table.CATEGORY, id=category_id)

    except IntegrityError as e:
        print(str(e), 'hello form delete_processing')
        await callback.answer(text=formater.lexicon.category['wrong'],
                              show_alert=True)
        return None

    except (OperationalError, TimeoutError, ConnectionError) as e:
        print(str(e), 'hello form delete_processing')
        await callback.answer(text=formater.lexicon.base['db_err'],
                              show_alert=True)
        return None

    except Exception:
        await callback.answer(text=formater.lexicon.base['base_err'],
                              show_alert=True)
        raise

    text = callback.message.text
    categories = await dbp.get_keyboard(table=Table.CATEGORY)

    keyboard = formater.dynamic_keyboard(data=categories,
                                         last_button='back',
                                         case='delete')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    return msg


@router.callback_query(FSM_Category.edit)
@router.callback_query(StateFilter(FSM_Category.showcase,
                                   FSM_Category.name,
                                   FSM_Category.description,
                                   FSM_Category.discount,
                                   FSM_Category.link),
                       or_f(F.data == 'add', F.data == 'back'))
async def widget(callback: CallbackQuery, dbp: DataBaseProcessing,
                 state: FSMContext, formater: Formater):

    state_data = await state.get_data()
    state_state = await state.get_state()

    if state_state == FSM_Category.edit:

        category_id = int(callback.data)
        category_object = await dbp.get_one(table=Table.CATEGORY,
                                            id=category_id)
        category = formater.to_dict(instance=category_object,
                                    template=Window.CATEGORY)

    else:

        category = state_data.get(Window.CATEGORY)

        if not category:
            category = {val: None for val in
                        formater.lexicon.templates[Window.CATEGORY]}

    text = formater.show_text(data=category, template=Window.CATEGORY)
    keyboard = formater.common_keyboard(default_keyboard='category_widget')

    if (photo := category.get('link')):
        msg = await callback.message.answer_photo(
                                            photo=photo,
                                            caption=text,
                                            reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
    await callback.message.delete()

    await state.update_data(category={**category})
    await state.set_state(FSM_Category.widget)
    return msg


@router.callback_query(StateFilter(FSM_Category.widget))
async def widget_reaction(callback: CallbackQuery, formater: Formater,
                          state: FSMContext):

    field = callback.data

    text = formater.lexicon.category['input'][field]
    keyboard = formater.common_keyboard(field, 'back')

    state_from_data = getattr(FSM_Category, field)

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    await state.set_state(state_from_data)
    return msg


@router.callback_query(StateFilter(FSM_Category.name,
                                   FSM_Category.description,
                                   FSM_Category.discount,
                                   FSM_Category.link))
async def del_category_field(callback: CallbackQuery, state: FSMContext,
                             formater: Formater):

    field_for_delete = callback.data

    state_data = await state.get_data()
    category = state_data.get(Window.CATEGORY)
    category[field_for_delete] = None

    text = formater.show_text(data=category, template=Window.CATEGORY)
    keyboard = formater.common_keyboard(default_keyboard='category_widget')

    if (photo := category.get('link')):
        msg = await callback.message.answer_photo(photo=photo,
                                                  caption=text,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)

    await callback.message.delete()
    await state.update_data(category={**category})
    await state.set_state(FSM_Category.widget)

    return msg


@router.message(StateFilter(FSM_Category.name,
                            FSM_Category.description,
                            FSM_Category.discount,
                            FSM_Category.link),
                CategoryInputValidation())
async def input_processing(message: Message, formater: Formater,
                           state: FSMContext, tail_cutter: TailCutter,
                           field: list[str, str | int]):

    state_data = await state.get_data()
    category = state_data.get('category')
    category[field[0]] = field[1]

    text = formater.show_text(data=category, template=Window.CATEGORY)
    keyboard = formater.common_keyboard(default_keyboard='category_widget')

    if (photo := category.get('link')):
        msg = await message.answer_photo(photo=photo,
                                         caption=text,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text,
                                   reply_markup=keyboard)

    await tail_cutter()
    await state.update_data(category={**category})
    await state.set_state(FSM_Category.widget)

    return msg


@router.message(StateFilter(FSM_Category.name,
                            FSM_Category.description,
                            FSM_Category.discount,
                            FSM_Category.link))
async def wrong_input_processing(message: Message, formater: Formater,
                                 state: FSMContext, tail_cutter: TailCutter):

    state_state = await state.get_state()
    field = state_state.split(':')[1]

    text = formater.lexicon.base['input_error']
    text += formater.lexicon.category['input'][field]
    keyboard = formater.common_keyboard(field, 'back')

    await tail_cutter()
    msg = await message.answer(text=text, reply_markup=keyboard)
    return msg
