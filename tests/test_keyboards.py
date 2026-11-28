"""Unit tests for Telegram keyboard generators."""

from src.keyboards import build_review_action_keyboard, get_main_menu_keyboard


def test_main_menu_keyboard_structure():
    keyboard = get_main_menu_keyboard()
    assert len(keyboard.keyboard) == 2
    button_texts = [btn.text for row in keyboard.keyboard for btn in row]
    assert "📋 Bekleyen Yorumlar" in button_texts
    assert "📊 İstatistikler" in button_texts
    assert "🕒 Son Yorumlar" in button_texts


def test_review_action_keyboard_callbacks():
    review_id = "test_review_123"
    keyboard = build_review_action_keyboard(review_id)
    assert len(keyboard.inline_keyboard) == 2
    callbacks = [btn.callback_data for row in keyboard.inline_keyboard for btn in row]
    assert f"approve:{review_id}" in callbacks
    assert f"regen:{review_id}" in callbacks
    assert f"skip:{review_id}" in callbacks
