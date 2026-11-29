"""Telegram keyboard builders for bot interactions."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Build persistent main reply menu keyboard."""
    keyboard = [
        [
            KeyboardButton(text="📋 Bekleyen Yorumlar"),
            KeyboardButton(text="📊 İstatistikler"),
        ],
        [
            KeyboardButton(text="🕒 Son Yorumlar"),
            KeyboardButton(text="🔍 Yeni Yorumları Kontrol Et"),
        ],
        [
            KeyboardButton(text="⚙️ Sistem Durumu"),
        ]
    ]
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="İşlem seçin veya komut yazın..."
    )


def build_review_action_keyboard(token: str) -> InlineKeyboardMarkup:
    """Build inline approval actions for a pending review card using short token."""
    buttons = [
        [
            InlineKeyboardButton(
                text="✅ Onayla & Haritaya Gönder",
                callback_data=f"approve:{token}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔄 Farklı Cevap Üret",
                callback_data=f"regen:{token}"
            ),
            InlineKeyboardButton(
                text="⏭️ Pas Geç",
                callback_data=f"skip:{token}"
            )
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
