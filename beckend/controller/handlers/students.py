from datetime import datetime
import os
import sys
import threading
import time
from telebot import types

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helper.error_handler import safe_handler
from view.calendar_view import create_calendar
from view.student_render import render_student_card


def register_student_handlers(bot, db, user_data, ui_refs, finance):
    @bot.callback_query_handler(func=lambda call: call.data == "none")
    @safe_handler(bot)
    def handle_none_callback(call):
        bot.answer_callback_query(call.id)

    @bot.message_handler(content_types=['contact'])
    @safe_handler(bot)
    def handle_contact(message):
        chat_id = message.chat.id
        contact = message.contact

        phone = contact.phone_number
        name = f"{contact.first_name} {contact.last_name or ''}".strip()
        username = message.from_user.username or "None"

        db.students.add_contact(name, phone, None, chat_id, f"@{username}")

        msg = bot.send_message(chat_id, f"💎 <b>{name}</b> в базе", parse_mode="HTML")
        threading.Timer(2.5, lambda: _safe_delete_message(bot, chat_id, msg.message_id)).start()

        ui_refs['handle_start'](message)

    # --- 1. ПЕРЕХОД ПО /id123 ---
    @bot.message_handler(regexp=r"^/id\d+")
    @safe_handler(bot)
    def handle_id_click(message):
        chat_id = message.chat.id
        _safe_delete_message(bot, chat_id, message.message_id)

        raw_id = message.text.replace("/id", "", 1).strip()
        if not raw_id.isdigit():
            return

        student_id = int(raw_id)
        student_data = db.students.get_by_id(student_id)
        if not student_data:
            bot.send_message(chat_id, "❌ Ученик не найден")
            return

        m_id = ui_refs.get('welcome_msg_id')
        if m_id:
            try:
                bot.edit_message_text(
                    "⌛ <b>Загрузка профиля...</b>",
                    chat_id,
                    m_id,
                    parse_mode="HTML"
                )
                render_student_card(bot, chat_id, student_data, finance, is_search=True, edit_msg_id=m_id)
                return
            except Exception as e:
                print(f"Edit failed, sending new: {e}")

        new_m_id = render_student_card(bot, chat_id, student_data, finance, is_search=True)
        if new_m_id:
            ui_refs['welcome_msg_id'] = new_m_id

    # --- 2. БЫСТРЫЙ ПРОФИЛЬ / НАЗАД В ПРОФИЛЬ ---
    @bot.callback_query_handler(func=lambda call: call.data.startswith(("fast_view_", "view_stu_")))
    @safe_handler(bot)
    def fast_open_card(call):
        chat_id = call.message.chat.id
        raw_id = call.data.rsplit("_", 1)[-1]

        if raw_id == "all":
            return

        if not raw_id.isdigit():
            bot.answer_callback_query(call.id, "❌ Некорректный ID", show_alert=True)
            return

        student_id = int(raw_id)
        ui_refs['show_loading'](chat_id, "⌛ <b>Загрузка...</b>", call=call)

        student_data = db.students.get_by_id(student_id)
        if student_data:
            render_student_card(
                bot,
                chat_id,
                student_data,
                finance,
                is_search=True,
                edit_msg_id=call.message.message_id
            )
        else:
            bot.answer_callback_query(call.id, "❌ Ученик не найден", show_alert=True)

    # --- 3. НАСТРОЙКИ ---
    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_stu_"))
    @safe_handler(bot)
    def student_settings(call):
        chat_id = call.message.chat.id
        student_id = call.data.rsplit("_", 1)[-1]

        ui_refs['show_loading'](chat_id, "⚙️ <b>Загрузка...</b>", call=call)

        student = db.students.get_by_id(student_id)
        if not student:
            bot.answer_callback_query(call.id, "❌ Ученик не найден", show_alert=True)
            return

        phone_display = student['phone'] if not str(student['phone']).startswith('id_') else '—'
        settings_text = (
            f"⚙️ <b>Настройки:</b> {student['name']}\n"
            "──────────────────────────\n"
            f"💰 <b>Цена:</b> <code>{student['lesson_price']} PLN</code>\n"
            f"📱 <b>Тел:</b> <code>{phone_display}</code>"
        )

        is_active = student.get('status') == 'active'
        archive_btn_text = "📁 В архив" if is_active else "✅ Восстановить"
        archive_callback = f"archive_stu_{student_id}" if is_active else f"restore_stu_{student_id}"

        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("🏷️ Имя", callback_data=f"edit_name_{student_id}"),
            types.InlineKeyboardButton("💰 Цена", callback_data=f"edit_price_{student_id}"),
            types.InlineKeyboardButton(archive_btn_text, callback_data=archive_callback),
            types.InlineKeyboardButton("🔙 В профиль", callback_data=f"fast_view_{student_id}")
        )

        bot.edit_message_text(
            settings_text,
            chat_id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode="HTML"
        )

    # --- 4. СМЕНА ЦЕНЫ ---
    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_price_"))
    @safe_handler(bot)
    def edit_price_init(call):
        student_id = call.data.rsplit("_", 1)[-1]
        user_data[call.from_user.id] = {
            'step': 'waiting_new_price',
            'edit_student_id': student_id,
            'last_instruction_id': call.message.message_id
        }

        markup = types.InlineKeyboardMarkup().add(
            types.InlineKeyboardButton("🔙 Отмена", callback_data=f"edit_stu_{student_id}")
        )
        bot.edit_message_text(
            "💰 <b>Введите новую цену (PLN):</b>",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode="HTML"
        )

    # --- 5. ДОБАВЛЕНИЕ УЧЕНИКА ---
    @bot.callback_query_handler(func=lambda call: call.data == "add_student")
    @safe_handler(bot)
    def add_student_init(call):
        user_id = call.from_user.id
        chat_id = call.message.chat.id

        user_data[user_id] = {
            'step': 'waiting_name',
            'last_instruction_id': call.message.message_id
        }

        markup = types.InlineKeyboardMarkup().add(
            types.InlineKeyboardButton("❌ Отмена", callback_data="cancel_add")
        )

        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text="📝 <b>Введите данные:</b>\n<code>@username Имя</code>",
            parse_mode="HTML",
            reply_markup=markup
        )

    # --- 6. АРХИВАЦИЯ / ВОССТАНОВЛЕНИЕ ---
    @bot.callback_query_handler(func=lambda call: call.data.startswith(("archive_stu_", "restore_stu_")))
    @safe_handler(bot)
    def handle_archive_status(call):
        action = "archive" if call.data.startswith("archive_stu_") else "restore"
        student_id = call.data.rsplit("_", 1)[-1]
        new_status = 'inactive' if action == 'archive' else 'active'

        result = db.students.set_status(student_id, new_status)
        if result:
            alert_text = "📁 Ученик перенесен в архив" if action == 'archive' else "✅ Ученик восстановлен"
            bot.answer_callback_query(call.id, alert_text)
            ui_refs['handle_start'](call.message)
        else:
            bot.answer_callback_query(call.id, "❌ Ошибка: ученик не найден")

    # --- 7. РЕДАКТИРОВАНИЕ ИМЕНИ ---
    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_name_"))
    @safe_handler(bot)
    def start_edit_name(call):
        user_id = call.from_user.id
        student_id = call.data.rsplit("_", 1)[-1]

        user_data[user_id] = {
            'step': 'waiting_edit_name',
            'edit_student_id': student_id,
            'last_instruction_id': call.message.message_id
        }

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="📝 <b>Введите новое имя ученика:</b>",
            parse_mode="HTML",
            reply_markup=types.InlineKeyboardMarkup().add(
                types.InlineKeyboardButton("🔙 Отмена", callback_data=f"edit_stu_{student_id}")
            )
        )

    # --- 8. ОБЩИЙ КАЛЕНДАРЬ И ЗАНЯТИЯ ЗА ДЕНЬ ---
    @bot.callback_query_handler(func=lambda call: call.data == "calendar_full_view")
    @safe_handler(bot)
    def show_main_calendar(call):
        now = datetime.now()
        markup = create_calendar(
            student_id="all",
            year=now.year,
            month=now.month,
            mode="view",
            db=db
        )

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=(
                "🗓 <b>Общий график занятий</b>\n\n"
                "Ниже представлена ваша загрузка. Дни с уроками помечены маркером 🔹. "
                "Нажмите на день для просмотра деталей."
            ),
            reply_markup=markup,
            parse_mode="HTML"
        )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("all_cal_day_"))
    @safe_handler(bot)
    def show_all_lessons_on_day(call):
        params = call.data.split("_")
        year, month, day = params[3], params[4], params[5]
        date_str = f"{year}-{int(month):02d}-{int(day):02d}"

        query = """
            SELECT l.lesson_time, c.name
            FROM lessons l
            JOIN contacts c ON l.student_id = c.id
            WHERE date(l.lesson_date) = date(?)
            ORDER BY l.lesson_time ASC
        """
        lessons = db.execute(query, (date_str,), fetchall=True) or []

        text = (
            f"🗓 <b>Занятия на {day}.{month}.{year}</b>\n"
            "──────────────────────────\n"
        )

        if not lessons:
            text += "Записей не найдено."
        else:
            for res in lessons:
                time_val = res.get('lesson_time', '--:--')
                name_val = res.get('name', 'Ученик')
                text += f"🕒 <code>{time_val}</code> — <b>{name_val}</b>\n"

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 К календарю", callback_data=f"cal_nav_all_view_{year}_{month}"))

        bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode="HTML"
        )


def _safe_delete_message(bot, chat_id, message_id):
    if not message_id:
        return
    try:
        bot.delete_message(chat_id, message_id)
    except Exception:
        pass


# --- ВНЕШНИЕ ФУНКЦИИ ---

def handle_student_text(bot, db, message, user_data, ui_refs):
    user_id = message.from_user.id
    chat_id = message.chat.id
    text = message.text.strip()

    parts = text.split()
    username = parts[0] if parts and parts[0].startswith('@') else "None"
    name = " ".join(parts[1:]) if username != "None" and len(parts) > 1 else text.replace('@', '')

    db.students.add_contact(name, f"id_{int(time.time())}", None, chat_id, username)

    state = user_data.get(user_id, {})
    _safe_delete_message(bot, chat_id, state.get('last_instruction_id'))
    _safe_delete_message(bot, chat_id, message.message_id)

    if user_id in user_data:
        user_data[user_id]['step'] = None
    ui_refs['handle_start'](message)


def handle_price_update(bot, db, finance, message, user_id, student_id, user_data, ui_refs):
    chat_id = message.chat.id
    raw_price = message.text.strip()

    try:
        new_price = int(raw_price)
    except ValueError:
        bot.send_message(chat_id, "⚠ Введите число!")
        return

    state = user_data.get(user_id, {})
    _safe_delete_message(bot, chat_id, message.message_id)

    current_balance = finance.get_actual_balance(student_id)
    if db.students.set_new_lesson_price(student_id, new_price, current_balance):
        student_data = db.students.get_by_id(student_id)
        render_student_card(
            bot,
            chat_id,
            student_data,
            finance,
            is_search=True,
            edit_msg_id=state.get('last_instruction_id')
        )
        if user_id in user_data:
            user_data[user_id]['step'] = None


def handle_save_edited_name(bot, db, message, student_id, user_data, ui_refs, finance):
    chat_id = message.chat.id
    user_id = message.from_user.id
    new_name = message.text.strip()

    if not new_name:
        bot.send_message(chat_id, "⚠️ Имя не может быть пустым.")
        return

    try:
        db.students.set_new_name(student_id, new_name)

        if user_id not in user_data:
            user_data[user_id] = {}
        user_data[user_id]['step'] = None

        _safe_delete_message(bot, chat_id, message.message_id)

        student_data = db.students.get_by_id(student_id)
        render_student_card(
            bot,
            chat_id,
            student_data,
            finance,
            is_search=True,
            edit_msg_id=ui_refs.get('welcome_msg_id')
        )

        temp = bot.send_message(chat_id, f"✅ Имя изменено на <b>{new_name}</b>", parse_mode="HTML")
        threading.Timer(1.0, lambda: _safe_delete_message(bot, chat_id, temp.message_id)).start()

    except Exception as e:
        print(f"Error updating name: {e}")
        bot.send_message(chat_id, "❌ Не удалось изменить имя.")