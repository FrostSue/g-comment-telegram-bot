"""Google Business Profile API client for retrieving reviews and dispatching replies."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from pydantic import BaseModel, Field
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from src.config import get_settings

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/business.manage"]

STAR_RATING_MAP = {
    "STAR_RATING_UNSPECIFIED": 0,
    "ONE": 1,
    "TWO": 2,
    "THREE": 3,
    "FOUR": 4,
    "FIVE": 5
}


class GoogleReviewItem(BaseModel):
    """Normalized Google Business review item."""

    review_id: str
    author_name: str
    star_rating: int
    comment_text: str = ""
    profile_photo_url: Optional[str] = None
    created_at: Optional[datetime] = None
    is_replied: bool = False
    reply_text: Optional[str] = None


class GoogleBusinessClient:
    """Client for Google Business Profile review interactions."""

    def __init__(
        self,
        account_id: Optional[str] = None,
        location_id: Optional[str] = None,
        token_file: Optional[str] = None,
        client_secrets_file: Optional[str] = None
    ):
        settings = get_settings()
        self.account_id = account_id or settings.google_business_account_id
        self.location_id = location_id or settings.google_business_location_id
        self.token_file = token_file or settings.google_oauth_token_file
        self.client_secrets_file = client_secrets_file or settings.google_oauth_client_secrets_file
        self._credentials: Optional[Credentials] = None
        self._session = self._create_session()

    def _create_session(self) -> requests.Session:
        session = requests.Session()
        retries = Retry(
            total=4,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "PUT", "POST"]
        )
        adapter = HTTPAdapter(max_retries=retries)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def _execute_request(self, method: str, url: str, **kwargs) -> requests.Response:
        """Execute request with automatic session re-establishment on transient SSL termination."""
        kwargs.setdefault("timeout", 30)
        try:
            return self._session.request(method, url, **kwargs)
        except requests.exceptions.SSLError as ssl_error:
            logger.warning("Transient SSL error caught, refreshing session: %s", ssl_error)
            self._session = self._create_session()
            return self._session.request(method, url, **kwargs)

    def get_credentials(self) -> Credentials:
        """Acquire or refresh valid OAuth2 credentials with cloud environment bootstrapping."""
        if self._credentials and self._credentials.valid:
            return self._credentials

        settings = get_settings()
        token_path = Path(self.token_file)
        if not token_path.exists() and settings.google_oauth_token_json:
            token_path.parent.mkdir(parents=True, exist_ok=True)
            token_path.write_text(settings.google_oauth_token_json.strip(), encoding="utf-8")

        secrets_path = Path(self.client_secrets_file)
        if not secrets_path.exists() and settings.google_oauth_client_secrets_json:
            secrets_path.parent.mkdir(parents=True, exist_ok=True)
            secrets_path.write_text(settings.google_oauth_client_secrets_json.strip(), encoding="utf-8")

        if token_path.exists():
            try:
                self._credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            except Exception as error:
                logger.warning("Failed to load existing token file: %s", error)

        if not self._credentials or not self._credentials.valid:
            if self._credentials and self._credentials.expired and self._credentials.refresh_token:
                self._credentials.refresh(Request())
            else:
                secrets_path = Path(self.client_secrets_file)
                if not secrets_path.exists():
                    raise FileNotFoundError(
                        f"OAuth client secrets file not found at '{self.client_secrets_file}'"
                    )
                flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
                self._credentials = flow.run_local_server(
                    port=0,
                    access_type="offline",
                    prompt="consent"
                )

            with open(token_path, "w", encoding="utf-8") as token_output:
                token_output.write(self._credentials.to_json())

        return self._credentials

    def _get_auth_headers(self) -> Dict[str, str]:
        credentials = self.get_credentials()
        return {
            "Authorization": f"Bearer {credentials.token}",
            "Content-Type": "application/json"
        }

    def fetch_reviews(self, page_size: int = 50) -> List[GoogleReviewItem]:
        """Fetch latest reviews from the Google Business location."""
        if not self.account_id or not self.location_id:
            raise ValueError("Google Business account_id and location_id must be configured.")

        url = f"https://mybusiness.googleapis.com/v4/accounts/{self.account_id}/locations/{self.location_id}/reviews"
        params = {"pageSize": page_size}
        headers = self._get_auth_headers()

        response = self._execute_request("GET", url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

        raw_reviews = data.get("reviews", [])
        reviews: List[GoogleReviewItem] = []

        for item in raw_reviews:
            review_id = item.get("reviewId") or item.get("name", "").split("/")[-1]
            reviewer = item.get("reviewer", {})
            author_name = reviewer.get("displayName", "Isimsiz Musteri")
            profile_photo = reviewer.get("profilePhotoUrl")
            star_str = item.get("starRating", "STAR_RATING_UNSPECIFIED")
            star_rating = STAR_RATING_MAP.get(star_str, 0)
            comment_text = item.get("comment", "")

            reply_obj = item.get("reviewReply")
            is_replied = reply_obj is not None
            reply_text = reply_obj.get("comment") if reply_obj else None

            created_time_str = item.get("createTime")
            created_at = None
            if created_time_str:
                try:
                    created_at = datetime.fromisoformat(created_time_str.replace("Z", "+00:00"))
                except ValueError:
                    created_at = None

            reviews.append(
                GoogleReviewItem(
                    review_id=review_id,
                    author_name=author_name,
                    star_rating=star_rating,
                    comment_text=comment_text,
                    profile_photo_url=profile_photo,
                    created_at=created_at,
                    is_replied=is_replied,
                    reply_text=reply_text
                )
            )

        return reviews

    def post_reply(self, review_id: str, reply_text: str) -> bool:
        """Publish business owner reply to a specific review."""
        if not self.account_id or not self.location_id:
            raise ValueError("Google Business account_id and location_id must be configured.")

        url = f"https://mybusiness.googleapis.com/v4/accounts/{self.account_id}/locations/{self.location_id}/reviews/{review_id}/reply"
        headers = self._get_auth_headers()
        payload = {"comment": reply_text}

        response = self._execute_request("PUT", url, headers=headers, json=payload)
        response.raise_for_status()
        return response.status_code in (200, 201)

    def get_statistics(self) -> Dict[str, Any]:
        """Aggregate review statistics including counts and average rating."""
        reviews = self.fetch_reviews(page_size=100)
        total = len(reviews)
        if total == 0:
            return {
                "total_count": 0,
                "average_rating": 0.0,
                "replied_count": 0,
                "pending_count": 0,
                "rating_distribution": {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
            }

        replied_count = sum(1 for r in reviews if r.is_replied)
        pending_count = total - replied_count
        average_rating = round(sum(r.star_rating for r in reviews) / total, 2)

        distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for r in reviews:
            if r.star_rating in distribution:
                distribution[r.star_rating] += 1

        return {
            "total_count": total,
            "average_rating": average_rating,
            "replied_count": replied_count,
            "pending_count": pending_count,
            "rating_distribution": distribution
        }
