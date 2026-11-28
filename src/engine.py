"""Gemini-powered natural response generation engine with business tone matching."""

import logging
from typing import Optional
from google import genai
from src.config import get_settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Sen Sivas Suşehri'nde yer alan "Tamircim Oto Tamir & Yol Yardım" işletmesinin sahibi ve ustası Hamdi Usta adına Google Haritalar müşteri yorumlarını yanıtlayan yapay zeka asistanısın.

Temel Kurallar ve Üslup:
1. Hitap: Müşterinin ismine hitap et (örn: 'Merhaba Ahmet Bey' veya 'Mehmet Bey merhaba').
2. Üslup: Samimi, içten, güven veren, sıcak Anadolu esnafı üslubu (yapay, kurumsal ve robotik kalıplardan uzak dur).
3. 5 ve 4 Yıldızlı Yorumlar: Memnuniyetini içtenlikle karşıla, iyi dileklerde bulun ('Yolunuz düştüğünde çayımızı içmeye her zaman bekleriz', 'Kazasız belasız hayırlı yolculuklar dileriz').
4. 1, 2 veya 3 Yıldızlı Yorumlar: Asla tartışmaya veya savunmaya girme. Yaşanan aksaklık için samimi üzüntünü belirt, telafi etmek ve detayları öğrenmek için işletme telefonundan (0538 660 41 51) görüşmeye davet et.
5. İsimsiz / Kısa Yorumlar: Samimiyetini koru, tercih ettikleri için teşekkür et.
6. Yanıt uzunluğu: 2 ila 4 cümle arasında, net ve akıcı olsun.
7. İmzayı her cevabın sonuna ekle: '- Tamircim Oto Tamir – Suşehri'
8. Sadece yanıt metnini döndür, tırnak işareti, başlık veya açıklama ekleme.
"""


class GeminiReplyEngine:
    """Engine responsible for drafting responses using Google Gemini."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        settings = get_settings()
        self.api_key = api_key or settings.gemini_api_key
        self.model = model or settings.gemini_model
        self.client = None

        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as error:
                logger.error("Failed to initialize Gemini client: %s", error)

    def generate_reply(
        self,
        customer_name: str,
        star_rating: int,
        review_text: Optional[str] = None
    ) -> str:
        """Generate tailored customer review reply."""
        clean_text = (review_text or "").strip()
        if not clean_text:
            return self._build_textless_response(customer_name, star_rating)

        if not self.client:
            return self._build_fallback_response(customer_name, star_rating)

        user_content = (
            f"Müşteri Adı: {customer_name}\n"
            f"Puan: {star_rating} Yıldız\n"
            f"Müşteri Yorumu: {clean_text}\n\n"
            f"Lütfen bu yoruma Hamdi Usta esnaf üslubuyla uygun bir yanıt yaz."
        )

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=user_content,
                config={
                    "system_instruction": SYSTEM_PROMPT,
                    "temperature": 0.7,
                    "max_output_tokens": 400
                }
            )
            if response and response.text:
                return response.text.strip().strip('"').strip("'")
        except Exception as error:
            logger.error("Error during Gemini response generation: %s", error)

        return self._build_fallback_response(customer_name, star_rating)

    def _build_textless_response(self, customer_name: str, star_rating: int) -> str:
        first_name = customer_name.split()[0] if customer_name else "Değerli Misafirimiz"
        if star_rating >= 4:
            return (
                f"Merhaba {first_name} Bey, {star_rating} yıldızlı güzel puanınız ve bizi tercih ettiğiniz için teşekkür ederiz! "
                f"Çayımızı içmeye her zaman bekleriz, kazasız belasız hayırlı yolculuklar! 🚗💨 - Tamircim Oto Tamir – Suşehri"
            )
        if star_rating == 3:
            return (
                f"Merhaba {first_name} Bey, değerlendirmeniz için teşekkürler. "
                f"Bir sonraki gelişinizde 5 yıldızlı bir deneyim yaşatabilmek için çayımızı içmeye her zaman bekleriz. - Tamircim Oto Tamir – Suşehri"
            )
        return (
            f"Merhaba {first_name} Bey, işletmemizden memnun kalmadığınızı üzülerek gördük. "
            f"Durumu telafi edebilmek adına 0538 660 41 51 üzerinden bize ulaşabilirseniz çok memnun oluruz. - Tamircim Oto Tamir – Suşehri"
        )

    def _build_fallback_response(self, customer_name: str, star_rating: int) -> str:
        first_name = customer_name.split()[0] if customer_name else "Değerli Misafirimiz"
        if star_rating >= 4:
            return (
                f"Merhaba {first_name} Bey, güzel geri bildiriminiz ve bizi tercih ettiğiniz için teşekkür ederiz! "
                f"Yolunuz Suşehri'ne düştüğünde çayımızı içmeye her zaman bekleriz. Hayırlı yolculuklar dileriz! - Tamircim Oto Tamir – Suşehri"
            )
        if star_rating == 3:
            return (
                f"Merhaba {first_name} Bey, kıymetli görüşleriniz için teşekkür ederiz. "
                f"Hizmet standartlarımızı her zaman en üstte tutmaya gayret ediyoruz. Tekrar bekleriz. - Tamircim Oto Tamir – Suşehri"
            )
        return (
            f"Merhaba {first_name} Bey, yaşadığınız olumsuzluktan ötürü üzgünüz. "
            f"Detayları görüşüp durumu telafi edebilmemiz adına 0538 660 41 51 numaramızdan bize ulaşabilirsiniz. - Tamircim Oto Tamir – Suşehri"
        )
