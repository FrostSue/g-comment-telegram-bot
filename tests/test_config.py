"""Unit tests for configuration models and environment loader."""

from src.config import Settings


def test_settings_initialization():
    settings = Settings(
        TELEGRAM_BOT_TOKEN="mock_bot_token",
        TELEGRAM_ADMIN_CHAT_ID=123456789,
        GEMINI_API_KEY="mock_gemini_key",
        GEMINI_MODEL="gemini-2.5-flash"
    )
    assert settings.telegram_bot_token == "mock_bot_token"
    assert settings.telegram_admin_chat_id == 123456789
    assert settings.gemini_api_key == "mock_gemini_key"
    assert settings.gemini_model == "gemini-2.5-flash"
    assert settings.google_oauth_token_file == "token.json"
