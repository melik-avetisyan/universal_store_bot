from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.middlewares.functions import TailCutter
from app.keyboards_text.formater import Formater
from app.db.processing import DataBaseProcessing
from app.enums.enums import Table, Role, Window, Entity
from app.filters.filters import RoleFilter, ProductInputValidation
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


@router.callback_query(FSM_Category.showcase)
@router.callback_query(StateFilter(FSM_Product.delete,
                                   FSM_Product.edit,
                                   FSM_Product.view,
                                   FSM_Product.widget),
                       F.data.in_(['back', 'save']))
async def category_owerview(callback: CallbackQuery, state: FSMContext,
                            formater: Formater, dbp: DataBaseProcessing):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_state = await state.get_state()

    if state_state == FSM_Category.showcase:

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
                                    template=Table.CATEGORY)

        await state.update_data(category={**category})

    elif callback.data == 'save':

        state_data = await state.get_data()
        product = state_data.get(Entity.PRODUCT)

        for field in formater.lexicon.product['strict_fields']:
            if not product.get(field):
                await callback.answer(text=formater.lexicon.
                                      product['alert'][field],
                                      show_alert=True)
                return None

        step = product.get('step')
        if not step:
            product['step'] = 1

        try:

            await dbp.recording(table=Table.PRODUCT, **product)

        except IntegrityError:

            await callback.answer(text=formater.lexicon.product['wrong'],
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

    state_data = await state.get_data()
    category = state_data.get(Entity.CATEGORY)
    category_id = category['id']

    text = formater.to_text(data=category, template=Entity.CATEGORY,
                            role=Role.USER)
    text += formater.lexicon.man[Role.ADMIN][Window.CATEGORY]

    try:

        products = await dbp.get_keyboard(table=Table.PRODUCT,
                                          is_active=True,
                                          category_id=category_id)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    keyboard = formater.dynamic_keyboard(data=products,
                                         default_kb='product_control',
                                         last_button='back')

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
    await state.set_state(FSM_Product.owerview)
    await state.update_data(category={**category})

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Product.edit)
@router.callback_query(StateFilter(FSM_Product.owerview,
                                   FSM_Product.name,
                                   FSM_Product.description,
                                   FSM_Product.unit,
                                   FSM_Product.price,
                                   FSM_Product.step,
                                   FSM_Product.in_stock,
                                   FSM_Product.link),
                       F.data.in_(['add', 'back']))
async def widget(callback: CallbackQuery, state: FSMContext,
                 dbp: DataBaseProcessing, formater: Formater):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_state = await state.get_state()

    if callback.data == 'add':

        state_data = await state.get_data()
        category = state_data.get(Entity.CATEGORY)

        product = {key: None if key not in ('step', 'in_stock') else value[-1]
                   for key, value in
                   formater.lexicon.templates[Window.PRODUCT].items()
                   }

        product['category_id'] = category['id']

    elif state_state == FSM_Product.edit:

        product_id = int(callback.data)

        try:

            product_object = await dbp.get_instance(table=Table.PRODUCT,
                                                    id=product_id)
        except Exception as e:

            keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
            text = formater.lexicon.base['base_err']
            await callback.message.delete()
            msg = await callback.message.answer(text=text,
                                                reply_markup=keyboard)
            await state.clear()
            e.telegram_message = msg
            raise

        product = formater.to_dict(instance=product_object,
                                   template=Entity.PRODUCT)

    else:
        state_data = await state.get_data()
        product = state_data.get(Entity.PRODUCT)

    _product = product.copy()
    if desc := _product.get('description'):
        if len(desc) > 145:
            _product['description'] = desc[:145].rstrip() + '...'

    text = formater.lexicon.man[Role.ADMIN][Window.PRODUCT_FILL]
    text += formater.to_text(data=_product, template=Entity.PRODUCT,
                             role=Role.ADMIN)

    link = product.get('link')
    keyboard = formater.common_keyboard(default_keyboard='product_widget')

    if link:
        msg = await callback.message.answer_photo(caption=text,
                                                  photo=link,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)

    await callback.message.delete()

    await state.set_state(FSM_Product.widget)
    await state.update_data(product={**product})

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Product.owerview, F.data.in_(['edit', 'delete']))
async def edit_or_del_order(callback: CallbackQuery, formater: Formater,
                            state: FSMContext, dbp: DataBaseProcessing):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    button = callback.data
    state_data = await state.get_data()
    category = state_data.get(Entity.CATEGORY)
    category_id = category['id']

    text = formater.lexicon.product[button]

    try:
        product_objects = await dbp.get_keyboard(table=Table.PRODUCT,
                                                 category_id=category_id,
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

    keyboard = formater.dynamic_keyboard(data=product_objects,
                                         last_button='back',
                                         case=button)

    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await callback.message.delete()

    state_from_data = getattr(FSM_Product, button)
    await state.set_state(state_from_data)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Product.delete)
async def del_processing(callback: CallbackQuery, dbp: DataBaseProcessing,
                         formater: Formater, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    product_id = int(callback.data)

    try:
        await dbp.change_field_by_id(table=Table.PRODUCT, id=product_id,
                                     target_field='is_active', new_value=False)

        state_data = await state.get_data()
        category = state_data.get(Entity.CATEGORY)
        category_id = category['id']

        text = callback.message.text

        product_objects = await dbp.get_keyboard(table=Table.PRODUCT,
                                                 category_id=category_id,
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

    keyboard = formater.dynamic_keyboard(data=product_objects,
                                         last_button='back', case='delete')

    msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await callback.message.delete()

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Product.widget,
                       F.data.in_(['unit', 'in_stock']))
async def unit_or_stock_choice(callback: CallbackQuery, state: FSMContext,
                               formater: Formater):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    field = callback.data

    dict_width = 4 if field == 'unit' else 2

    state_data = await state.get_data()
    product = state_data.get(Entity.PRODUCT)

    text = formater.lexicon.product['input'][field]
    keyboard = formater.to_radio_kb(instance=product,
                                    field=field,
                                    entity=Entity.PRODUCT,
                                    last_button='back',
                                    dict_width=dict_width)

    msg = await callback.message.answer(text=text,
                                        reply_markup=keyboard)
    await callback.message.delete()
    state_from_data = getattr(FSM_Product, field)
    await state.set_state(state_from_data)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(StateFilter(FSM_Product.unit,
                                   FSM_Product.in_stock))
async def unit_or_stock_process(callback: CallbackQuery, state: FSMContext,
                                formater: Formater):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_state = await state.get_state()
    state_data = await state.get_data()

    product = state_data.get(Entity.PRODUCT)
    field = state_state.split(':')[1]

    choice = callback.data

    template = getattr(formater.lexicon, Entity.PRODUCT)

    if field == 'unit':
        result = template[field][choice]
        product[field] = result

    else:
        result = True if choice == field else False
        product[field] = result

    _product = product.copy()
    if desc := _product.get('description'):
        if len(desc) > 145:
            _product['description'] = desc[:145].rstrip() + '...'

    text = formater.lexicon.man[Role.ADMIN][Window.PRODUCT_FILL]
    text += formater.to_text(data=_product, template=Entity.PRODUCT,
                             role=Role.ADMIN)

    link = product.get('link')
    keyboard = formater.common_keyboard(default_keyboard='product_widget')

    if link:
        msg = await callback.message.answer_photo(caption=text,
                                                  photo=link,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)

    await callback.message.delete()

    await state.set_state(FSM_Product.widget)
    await state.update_data(product={**product})

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Product.widget)
async def widget_reactions(callback: CallbackQuery, formater: Formater,
                           state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    field = callback.data

    text = formater.lexicon.product['input'][field]
    keyboard = formater.common_keyboard(field, 'back')

    await callback.message.delete()
    msg = await callback.message.answer(text=text, reply_markup=keyboard)

    state_from_data = getattr(FSM_Product, field)
    await state.set_state(state_from_data)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(StateFilter(FSM_Product.name,
                                   FSM_Product.description,
                                   FSM_Product.link,
                                   FSM_Product.price,
                                   FSM_Product.step))
async def del_product_field(callback: CallbackQuery, formater: Formater,
                            state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    field = callback.data
    state_data = await state.get_data()
    product = state_data.get(Entity.PRODUCT)
    product[field] = None

    _product = product.copy()
    if desc := _product.get('description'):
        if len(desc) > 145:
            _product['description'] = desc[:145].rstrip() + '...'

    text = formater.lexicon.man[Role.ADMIN][Window.PRODUCT_FILL]
    text += formater.to_text(data=_product, template=Entity.PRODUCT,
                             role=Role.ADMIN)

    keyboard = formater.common_keyboard(default_keyboard='product_widget')

    link = product.get('link')

    if link:
        msg = await callback.message.answer_photo(caption=text,
                                                  photo=link,
                                                  reply_markup=keyboard)
    else:
        msg = await callback.message.answer(text=text, reply_markup=keyboard)
    await callback.message.delete()

    await state.update_data(product={**product})
    await state.set_state(FSM_Product.widget)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.message(StateFilter(FSM_Product.name,
                            FSM_Product.description,
                            FSM_Product.link,
                            FSM_Product.price,
                            FSM_Product.step),
                ProductInputValidation())
async def input_processing(message: Message, formater: Formater,
                           tail_cutter: TailCutter, state: FSMContext,
                           field: tuple[str, str | float | int]):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_data = await state.get_data()
    product = state_data.get(Entity.PRODUCT)
    product[field[0]] = field[1]
    _product = product.copy()
    if desc := _product.get('description'):
        if len(desc) > 145:
            _product['description'] = desc[:145].rstrip() + '...'

    text = formater.lexicon.man[Role.ADMIN][Window.PRODUCT_FILL]
    text += formater.to_text(data=_product, template=Entity.PRODUCT,
                             role=Role.ADMIN)
    keyboard = formater.common_keyboard(default_keyboard='product_widget')

    link = product.get('link')

    if link:
        msg = await message.answer_photo(caption=text,
                                         photo=link,
                                         reply_markup=keyboard)
    else:
        msg = await message.answer(text=text, reply_markup=keyboard)
    await tail_cutter()

    await state.update_data(product={**product})
    await state.set_state(FSM_Product.widget)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.message(StateFilter(FSM_Product.name,
                            FSM_Product.description,
                            FSM_Product.link,
                            FSM_Product.price,
                            FSM_Product.step))
async def wrong_input_processing(message: Message, tail_cutter: TailCutter,
                                 state: FSMContext, formater: Formater):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_state = await state.get_state()
    field = state_state.split(':')[1]

    text = formater.lexicon.base['input_error']
    text += formater.lexicon.product['input'][field]

    keyboard = formater.common_keyboard(field, 'back')

    msg = await message.answer(text=text, reply_markup=keyboard)
    await tail_cutter()

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Product.owerview)
async def view_prepare(callback: CallbackQuery, dbp: DataBaseProcessing,
                       formater: Formater, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    state_data = await state.get_data()
    category = state_data[Entity.CATEGORY]
    category_id = category['id']

    try:
        products_id = await dbp.get_keyboard(table=Table.PRODUCT,
                                             custom_columns=['id'],
                                             category_id=category_id,
                                             is_active=True)

        identity_map = [row[0] for row in products_id]
        current_id = int(callback.data)
        current_index = identity_map.index(current_id)

        carousel = {}
        carousel['identity_map'] = identity_map
        carousel['current_index'] = current_index

        product_object = await dbp.get_instance(table=Table.PRODUCT,
                                                id=current_id)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
        text = formater.lexicon.base['base_err']
        await callback.message.delete()
        msg = await callback.message.answer(text=text,
                                            reply_markup=keyboard)
        await state.clear()
        e.telegram_message = msg
        raise

    product = formater.to_dict(instance=product_object,
                               template=Entity.PRODUCT)
    text = formater.to_text(data=product, template=Entity.PRODUCT,
                            role=Role.USER)

    text += formater.lexicon.man[Role.ADMIN][Window.PRODUCT]

    keyboard = formater.carousel_kb(amount=0.0,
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
    await state.update_data(carousel={**carousel}, basket={})
    await state.set_state(FSM_Product.view)

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'OUT \n{log_data}\n{log_state}')

    return msg


@router.callback_query(FSM_Product.view)
async def view_reactions(callback: CallbackQuery, dbp: DataBaseProcessing,
                         formater: Formater, state: FSMContext):

    log_data = await state.get_data()
    log_state = await state.get_state()
    logger.info(f'START \n{log_data}\n{log_state}')

    if callback.data in ('product_counter', 'amount', 'to_basket'):

        event = callback.data

        await callback.answer(text=formater.lexicon.product['alert'][event],
                              show_alert=True)
        return

    state_data = await state.get_data()
    carousel = state_data[Entity.CAROUSEL]
    basket = state_data[Entity.BASKET]

    current_index = carousel['current_index']
    identity_map = carousel['identity_map']

    if callback.data == 'backward':

        current_index -= 1
        if current_index < 0:
            current_index = len(identity_map)-1

    elif callback.data == 'forward':

        current_index += 1
        current_index = current_index % len(identity_map)

    carousel['current_index'] = current_index

    current_id = identity_map[current_index]
    current_id_str = str(current_id)

    try:
        product_object = await dbp.get_instance(table=Table.PRODUCT,
                                                id=current_id)
    except Exception as e:

        keyboard = formater.common_keyboard(default_keyboard=Role.ADMIN)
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

            cur_amount = basket.get(current_id_str, 0.0)

            if callback.data == 'plus':

                basket[current_id_str] = cur_amount + product['step']

                if basket[current_id_str] > 1000000:
                    basket[current_id_str] = 999999
            else:

                basket[current_id_str] = max(cur_amount - product['step'], 0.0)

        else:
            await callback.answer(text=formater.lexicon.base['stock_alert'],
                                  show_alert=True)
            return

    text = formater.to_text(data=product, template=Entity.PRODUCT,
                            role=Role.USER)
    text += formater.lexicon.man[Role.ADMIN][Window.PRODUCT]

    keyboard = formater.carousel_kb(amount=basket.get(current_id_str, 0.0),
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
