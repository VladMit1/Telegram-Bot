import os
import sys
from telebot import types

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helper.button_text_align import AlignedMarkup
from helper.ui_utils import delete_last_msg, save_last_msg


def _clean_name(name: str) -> str:
    return (name or "").strip()


def _format_pln(amount: int, signed: bool = False) -> str:
    val = int(amount)
    if signed:
        sign = "+" if val > 0 else ("-" if val < 0 else "")
    else:
        sign = "-" if val < 0 else ""
    formatted = f"{abs(val):,}".replace(",", " ")
    return f"{sign}{formatted} PLN"


def _format_lessons_block(count: int) -> str:
    return f"{int(count)} ур."


def _get_lessons_count(finance, student_id) -> int:
    try:
        report = finance.get_student_global_report(student_id)
        return int(report.get("total_lessons", 0))
    except Exception:
        return 0


def _format_payment_label(payment: dict) -> str:
    date_str = str(payment.get("date") or payment.get("created_at") or "").strip()
    method_str = str(payment.get("method") or payment.get("note") or "").strip()

    if len(date_str) >= 10 and date_str[4] == "-" and date_str[7] == "-":
        date_str = f"{date_str[8:10]}.{date_str[5:7]}"
    elif len(date_str) == 10 and date_str[2] == "." and date_str[5] == ".":
        date_str = date_str[:5]

    if date_str and method_str:
        return f"{date_str} {method_str}"
    return date_str or method_str or "Платёж"


def _deliver_message(bot, chat_id, text, markup, edit_msg_id=None, log_prefix="сообщения"):
    if edit_msg_id:
        try:
            bot.edit_message_text(text, chat_id, edit_msg_id, reply_markup=markup, parse_mode="HTML")
            return edit_msg_id
        except Exception as e:
            print(f"Ошибка редактирования {log_prefix}: {e}")

    try:
        delete_last_msg(bot, chat_id)
        sent_msg = bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)
        save_last_msg(chat_id, sent_msg.message_id)
        return sent_msg.message_id
    except Exception as e:
        print(f"Ошибка отправки {log_prefix}: {e}")
        return None


def get_main_markup():
    builder = AlignedMarkup(row_width=1)
    builder.add("➕ Добавить ученика", callback_data="add_student")
    builder.add("📁 Перейти в архив", callback_data="show_archive")
    builder.add("📅 Общий календарь", callback_data="calendar_full_view")
    builder.add("📊 Финансы", callback_data="finance_view")
    return builder.get_markup()


def render_student_card(bot, chat_id, student_data, finance, is_edit=False, is_search=False, edit_msg_id=None):
    if isinstance(student_data, (list, tuple)):
        s_id, name, phone, date_added = student_data[0], student_data[1], student_data[2], student_data[3]
        username = student_data[11] if len(student_data) > 11 else "None"
    else:
        s_id = student_data['id']
        name = student_data['name']
        phone = student_data['phone']
        date_added = student_data['created_at']
        username = student_data['username']

    actual_balance = finance.get_actual_balance(s_id)
    status_emoji, status_text = finance.get_financial_status(s_id, actual_balance)

    width_fixer = "ㅤ" * 22
    divider = "──────────────────────────"

    target = phone if phone and not str(phone).startswith('id_') else (username if username != "None" else None)
    chat_url = f"https://t.me/{str(target).replace('@', '').strip()}" if target else None

    builder = AlignedMarkup(row_width=2)
    if chat_url:
        builder.add("💬 Написать", url=chat_url)
    else:
        builder.add("💬 ———", callback_data="none")

    builder.add("📅 График", callback_data=f"open_calendar_{s_id}")
    builder.add("🎥 Урок", callback_data=f"start_lesson_{s_id}")
    builder.add("💳 Пополнить", callback_data=f"pay_{s_id}")
    builder.add("📋 Платежи", callback_data=f"history_pay_{s_id}")
    builder.add("📊 Отчет", callback_data=f"report_{s_id}")
    builder.add("⚙️ Опции", callback_data=f"edit_stu_{s_id}")

    markup = builder.get_markup()
    markup.add(types.InlineKeyboardButton("🔙 Назад к списку", callback_data="show_all"))

    phone_display = phone if phone and not str(phone).startswith('id_') else 'Не указан'
    caption = (
        f"👤 <b>Ученик:</b> {name}\n"
        f"📱 <b>Тел:</b> <code>{phone_display}</code>\n"
        f"📅 <b>Дата:</b> {date_added}\n"
        f"{divider}\n"
        f"{status_emoji} <b>Статус:</b> {status_text}\n"
        f"{width_fixer}"
    )

    return _deliver_message(bot, chat_id, caption, markup, edit_msg_id=edit_msg_id, log_prefix="карточки")


def render_student_list(bot, chat_id, students, finance, edit_msg_id=None, is_archive=False):
    builder = AlignedMarkup(row_width=1)
    divider = "─" * 24

    if not students:
        empty_title = "🔎 <b>Архив пуст</b>" if is_archive else "🔎 <b>Активных учеников нет</b>"
        msg_text = f"{empty_title}\n{divider}"
    else:
        title = "📁 <b>АРХИВ УЧЕНИКОВ</b>" if is_archive else "👥 <b>АКТИВНЫЕ УЧЕНИКИ</b>"
        msg_text = f"{title} ({len(students)})\n{divider}"

        structured_items = []
        for s in students:
            s_id, s_name = s['id'], s['name']
            balance = finance.get_actual_balance(s_id)
            lessons_count = _get_lessons_count(finance, s_id)
            status_emoji, _ = finance.get_financial_status(s_id, balance)

            structured_items.append({
                "emoji": status_emoji,
                "name": _clean_name(s_name),
                "lessons": _format_lessons_block(lessons_count),
                "balance": _format_pln(balance, signed=False),
                "callback_data": f"fast_view_{s_id}",
            })

        builder.add_structured_rows(
            structured_items,
            spacer_unit=1.0,
            base_gap=2.0,
            min_spacers=1,
            sep=" • ",
        )

    markup = builder.get_markup()

    if students:
        markup.add(types.InlineKeyboardButton("─── ▾ ───", callback_data="none"))

    if is_archive:
        markup.add(types.InlineKeyboardButton("🔙 Назад к активным", callback_data="main_menu"))
    else:
        markup.row(
            types.InlineKeyboardButton("➕ Добавить", callback_data="add_student"),
            types.InlineKeyboardButton("📁 Архив", callback_data="show_archive")
        )
        markup.row(
            types.InlineKeyboardButton("📅 Календарь", callback_data="calendar_full_view"),
            types.InlineKeyboardButton("📊 Финансы", callback_data="finance_view")
        )

    return _deliver_message(bot, chat_id, msg_text, markup, edit_msg_id=edit_msg_id, log_prefix="списка")


def render_payment_history(bot, chat_id, student_id, student_name, payments, edit_msg_id=None):
    builder = AlignedMarkup(row_width=1)

    if not payments:
        msg_text = f"📋 <b>Платежи:</b> {student_name}\n──────────────────────────\nПлатежей пока нет."
    else:
        msg_text = (
            f"📋 <b>Платежи:</b> {student_name} ({len(payments)})\n"
            f"──────────────────────────"
        )

        rows = []
        for p in payments:
            p_id = p.get("id", "")
            amount = p.get("amount", 0)
            emoji = "➕" if int(amount) > 0 else ("➖" if int(amount) < 0 else "💳")

            rows.append({
                "emoji": emoji,
                "label": _format_payment_label(p),
                "amount": _format_pln(amount, signed=True),
                "callback_data": f"payment_detail_{p_id}" if p_id else f"history_pay_{student_id}",
            })

        builder.add_payment_rows(rows, spacer_unit=1.0, base_gap=1.0, min_spacers=1)

    markup = builder.get_markup()
    markup.row(
        types.InlineKeyboardButton("💳 Пополнить", callback_data=f"pay_{student_id}"),
        types.InlineKeyboardButton("🔙 К карточке", callback_data=f"fast_view_{student_id}"),
    )

    return _deliver_message(bot, chat_id, msg_text, markup, edit_msg_id=edit_msg_id, log_prefix="платежей")