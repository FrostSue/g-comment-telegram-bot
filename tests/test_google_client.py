"""Unit tests for Google Business review data models."""

from src.google_client import GoogleReviewItem


def test_google_review_item_creation():
    item = GoogleReviewItem(
        review_id="rev_999",
        author_name="Ahmet Kaya",
        star_rating=5,
        comment_text="Cok guzel hizmet tesekkurler",
        is_replied=False
    )
    assert item.review_id == "rev_999"
    assert item.author_name == "Ahmet Kaya"
    assert item.star_rating == 5
    assert item.is_replied is False
    assert item.reply_text is None
