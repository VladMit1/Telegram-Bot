from telebot import types


class AlignedMarkup:
    MIN_CHAR_WEIGHT = 0.45
    MAX_CHAR_WEIGHT = 1.55
    DEFAULT_CHAR_WEIGHT = 1.0
    UPPER_CHAR_WEIGHT = 1.15
    EMOJI_SIZE = 1.8

    CHAR_WEIGHTS = {
        # Пробел, пунктуация и разделители
        " ": 0.45, ".": 0.45, ",": 0.45, ":": 0.5, ";": 0.5, "!": 0.5, "?": 0.8,
        "'": 0.4, '"': 0.55, "`": 0.45, "~": 0.8, "@": 1.2, "#": 0.95, "$": 0.9,
        "%": 1.2, "^": 0.8, "&": 1.05, "*": 0.65, "+": 0.85, "=": 0.85, "/": 0.65, "\\": 0.65,
        "(": 0.5, ")": 0.5, "[": 0.55, "]": 0.55, "{": 0.6, "}": 0.6,
        "-": 0.6, "–": 0.65, "—": 1.0, "_": 0.75, "|": 0.5, "•": 0.6,

        # Цифры 0–9
        "0": 0.9, "1": 0.7, "2": 0.85, "3": 0.85, "4": 0.9,
        "5": 0.85, "6": 0.9, "7": 0.8, "8": 0.9, "9": 0.9,

        # Кириллица — строчные
        "а": 0.96, "б": 0.92, "в": 0.9, "г": 0.75, "ґ": 0.75, "д": 1.0, "е": 0.85, "ё": 0.88,
        "ж": 1.18, "з": 0.82, "и": 1.03, "й": 1.03, "і": 0.48, "ї": 0.58,
        "к": 0.99, "л": 0.84, "м": 1.2, "н": 0.95, "о": 0.9, "п": 0.95, "р": 0.88,
        "с": 0.82, "т": 0.94, "у": 0.82, "ф": 1.2, "х": 0.88, "ц": 0.92, "ч": 0.88,
        "ш": 1.3, "щ": 1.35, "ъ": 0.88, "ы": 1.15, "ь": 0.78, "э": 0.88, "ю": 1.25, "я": 0.86,

        # Кириллица — заглавные
        "А": 1.05, "Б": 1.0, "В": 1.05, "Г": 0.9, "Ґ": 0.9, "Д": 1.15, "Е": 1.0, "Ё": 1.0,
        "Ж": 1.35, "З": 0.95, "И": 1.1, "Й": 1.1, "І": 0.6, "Ї": 0.7,
        "К": 1.05, "Л": 1.05, "М": 1.3, "Н": 1.1, "О": 1.1, "П": 1.1, "Р": 1.0,
        "С": 1.0, "Т": 1.0, "У": 1.0, "Ф": 1.3, "Х": 1.0, "Ц": 1.1, "Ч": 1.05,
        "Ш": 1.4, "Щ": 1.45, "Ъ": 1.05, "Ы": 1.25, "Ь": 1.0, "Э": 1.05, "Ю": 1.35, "Я": 1.1,

        # Латиница — строчные
        "a": 0.88, "b": 0.92, "c": 0.85, "d": 0.92, "e": 0.88, "f": 0.58, "g": 0.92,
        "h": 0.92, "i": 0.48, "j": 0.48, "k": 0.88, "l": 0.48, "m": 1.3, "n": 0.92,
        "o": 0.92, "p": 0.92, "q": 0.92, "r": 0.72, "s": 0.85, "t": 0.7, "u": 0.92,
        "v": 0.88, "w": 1.3, "x": 0.88, "y": 0.88, "z": 0.85,

        # Латиница — заглавные
        "A": 1.05, "B": 1.05, "C": 1.05, "D": 1.1, "E": 1.0, "F": 0.95, "G": 1.1,
        "H": 1.1, "I": 0.52, "J": 0.7, "K": 1.05, "L": 0.95, "M": 1.35, "N": 1.1,
        "O": 1.1, "P": 1.0, "Q": 1.1, "R": 1.05, "S": 1.0, "T": 1.0, "U": 1.1,
        "V": 1.05, "W": 1.35, "X": 1.05, "Y": 1.05, "Z": 1.0,

        # Частые диакритики (польская и европейская латиница)
        "ą": 0.88, "ć": 0.85, "ę": 0.88, "ł": 0.58, "ń": 0.92, "ó": 0.92, "ś": 0.85, "ź": 0.85, "ż": 0.85,
        "Ą": 1.05, "Ć": 1.05, "Ę": 1.0, "Ł": 0.95, "Ń": 1.1, "Ó": 1.1, "Ś": 1.0, "Ź": 1.0, "Ż": 1.0,
    }

    INVISIBLE_CODES = {0xFE0E, 0xFE0F, 0x200B, 0x200C, 0x200D}

    def __init__(self, row_width=2):
        self.buttons_data = []
        self.row_width = row_width

    @classmethod
    def _clamp_char(cls, weight: float) -> float:
        return max(cls.MIN_CHAR_WEIGHT, min(cls.MAX_CHAR_WEIGHT, weight))

    @classmethod
    def get_emoji_width(cls, emoji_text: str) -> float:
        clean = "".join(
            ch for ch in (emoji_text or "").strip()
            if ord(ch) not in cls.INVISIBLE_CODES
        )
        if not clean:
            return 0.0
        return cls.EMOJI_SIZE

    @classmethod
    def get_text_width(cls, text: str) -> float:
        total = 0.0
        for ch in text or "":
            code = ord(ch)
            if code in cls.INVISIBLE_CODES:
                continue
            if (0x1F300 <= code <= 0x1FAFF) or (0x2600 <= code <= 0x27BF):
                total += cls.EMOJI_SIZE
            elif ch in cls.CHAR_WEIGHTS:
                total += cls._clamp_char(cls.CHAR_WEIGHTS[ch])
            elif ch.isupper():
                total += cls._clamp_char(cls.UPPER_CHAR_WEIGHT)
            else:
                total += cls._clamp_char(cls.DEFAULT_CHAR_WEIGHT)
        return total

    @staticmethod
    def count_letters(text: str) -> int:
        return sum(1 for ch in (text or "") if ch.isalpha())

    def add(self, text, callback_data=None, url=None, web_app=None):
        self.buttons_data.append({
            "text": text.strip(),
            "callback_data": callback_data,
            "url": url,
            "web_app": web_app
        })

    def _append_aligned_rows(self, rows, spacer_unit=1.0, base_gap=0.0, min_spacers=1):
        if not rows:
            return

        max_total_w = max(r["total_w"] for r in rows)
        unit = spacer_unit if spacer_unit > 0 else 1.0

        for row in rows:
            diff = max(0.0, max_total_w - row["total_w"]) + max(0.0, float(base_gap))
            spacer_count = max(min_spacers, int(round(diff / unit)))
            spacer = "\u2800" * spacer_count

            if row["right_block"]:
                full_text = f"{row['left_block']}{spacer}{row['right_block']}"
            else:
                full_text = row["left_block"]

            self.buttons_data.append({
                "text": full_text,
                "callback_data": row["cb_data"],
                "url": None,
                "web_app": None
            })

    def add_structured_rows(
        self,
        items,
        spacer_unit=1.0,
        base_gap=0.0,
        min_spacers=1,
        sep=" • ",
        short_name_max_len=6,
        short_name_boost=0.55,
    ):
        if not items:
            return

        space_w = self._clamp_char(self.CHAR_WEIGHTS.get(" ", self.MIN_CHAR_WEIGHT))
        sep_w = self.get_text_width(sep) if sep else 0.0
        parsed = []

        for item in items:
            if isinstance(item, dict):
                emoji = (item.get("emoji") or "").strip()
                name = (item.get("name") or "").strip()
                lessons = (item.get("lessons") or "").strip()
                balance = (item.get("balance") or "").strip()
                cb_data = item.get("callback_data")
            else:
                emoji, name, lessons, balance, cb_data = item
                emoji = (emoji or "").strip()
                name = (name or "").strip()
                lessons = (lessons or "").strip()
                balance = (balance or "").strip()

            emoji_w = self.get_emoji_width(emoji)
            name_w = self.get_text_width(name)
            lessons_w = self.get_text_width(lessons) if lessons else 0.0
            balance_w = self.get_text_width(balance) if balance else 0.0

            letter_count = self.count_letters(name)
            boost = float(short_name_boost) if 0 < letter_count <= int(short_name_max_len) else 0.0

            left_block = f"{emoji} {name}".strip()
            left_w = emoji_w + (space_w if emoji and name else 0.0) + name_w + boost

            if lessons and balance:
                right_block = f"{lessons}{sep}{balance}"
                right_w = lessons_w + sep_w + balance_w
            elif lessons:
                right_block = lessons
                right_w = lessons_w
            elif balance:
                right_block = balance
                right_w = balance_w
            else:
                right_block = ""
                right_w = 0.0

            parsed.append({
                "left_block": left_block,
                "right_block": right_block,
                "total_w": left_w + right_w,
                "cb_data": cb_data,
            })

        self._append_aligned_rows(
            parsed,
            spacer_unit=spacer_unit,
            base_gap=base_gap,
            min_spacers=min_spacers,
        )

    def add_payment_rows(self, payments, spacer_unit=1.0, base_gap=1.0, min_spacers=1):
        if not payments:
            return

        space_w = self._clamp_char(self.CHAR_WEIGHTS.get(" ", self.MIN_CHAR_WEIGHT))
        parsed = []

        for item in payments:
            if isinstance(item, dict):
                emoji = (item.get("emoji") or "").strip()
                label = (item.get("label") or "").strip()
                amount = (item.get("amount") or "").strip()
                cb_data = item.get("callback_data")
            else:
                emoji, label, amount, cb_data = item
                emoji = (emoji or "").strip()
                label = (label or "").strip()
                amount = (amount or "").strip()

            emoji_w = self.get_emoji_width(emoji)
            label_w = self.get_text_width(label) if label else 0.0
            amount_w = self.get_text_width(amount) if amount else 0.0

            left_block = f"{emoji} {label}".strip()
            left_w = emoji_w + (space_w if emoji and label else 0.0) + label_w

            parsed.append({
                "left_block": left_block,
                "right_block": amount,
                "total_w": left_w + amount_w,
                "cb_data": cb_data,
            })

        self._append_aligned_rows(
            parsed,
            spacer_unit=spacer_unit,
            base_gap=base_gap,
            min_spacers=min_spacers,
        )

    def get_markup(self):
        markup = types.InlineKeyboardMarkup(row_width=self.row_width)
        if not self.buttons_data:
            return markup

        ready_buttons = [
            types.InlineKeyboardButton(
                text=b["text"],
                callback_data=b["callback_data"],
                url=b["url"],
                web_app=b["web_app"]
            )
            for b in self.buttons_data
        ]
        markup.add(*ready_buttons)
        return markup