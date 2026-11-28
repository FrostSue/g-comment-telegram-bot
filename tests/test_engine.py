"""Unit tests for Gemini reply generator engine."""

from src.engine import GeminiReplyEngine


def test_textless_five_star_generation():
    engine = GeminiReplyEngine(api_key="mock_key")
    response = engine._build_textless_response(customer_name="Caner Demir", star_rating=5)
    assert "Caner Bey" in response
    assert "Tamircim Oto Tamir" in response
    assert "5 yıldızlı" in response


def test_textless_low_star_generation():
    engine = GeminiReplyEngine(api_key="mock_key")
    response = engine._build_textless_response(customer_name="Hakan Celik", star_rating=1)
    assert "Hakan Bey" in response
    assert "0538 660 41 51" in response
    assert "memnun kalmadığınızı" in response


def test_fallback_reply_generation():
    engine = GeminiReplyEngine(api_key="mock_key")
    response = engine._build_fallback_response(customer_name="Serkan Yildiz", star_rating=4)
    assert "Serkan Bey" in response
    assert "Tamircim Oto Tamir" in response
