"""Unit tests for Telegram keyboard generators."""

from src.keyboards import build_review_action_keyboard, get_main_menu_keyboard


def test_main_menu_keyboard_structure():
    keyboard = get_main_menu_keyboard()
    assert len(keyboard.keyboard) == 3
    button_texts = [btn.text for row in keyboard.keyboard for btn in row]
    assert "📋 Bekleyen Yorumlar" in button_texts
    assert "📊 İstatistikler" in button_texts
    assert "🕒 Son Yorumlar" in button_texts
    assert "⚙️ Sistem Durumu" in button_texts


def test_review_action_keyboard_callbacks():
    token = "a" * 16
    keyboard = build_review_action_keyboard(token)
    assert len(keyboard.inline_keyboard) == 2
    callbacks = [btn.callback_data for row in keyboard.inline_keyboard for btn in row]
    assert f"approve:{token}" in callbacks
    assert f"regen:{token}" in callbacks
    assert f"skip:{token}" in callbacks
    assert all(len(cb.encode("utf-8")) <= 64 for cb in callbacks)
