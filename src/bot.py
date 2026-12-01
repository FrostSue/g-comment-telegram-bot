"""Telegram bot implementation for Google Business review management."""

import asyncio
import hashlib
import logging
from datetime import datetime
from typing import Any, Dict, Optional
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from src.config import get_settings
from src.engine import GeminiReplyEngine
from src.google_client import GoogleBusinessClient, GoogleReviewItem
from src.keyboards import build_review_action_keyboard, get_main_menu_keyboard
from src.security import AdminSecurityMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()
bot = Bot(token=settings.telegram_bot_token)
dp = Dispatcher()

dp.message.outer_middleware(AdminSecurityMiddleware())
dp.callback_query.outer_middleware(AdminSecurityMiddleware())

google_client = GoogleBusinessClient()
engine = GeminiReplyEngine()

review_cache: Dict[str, Dict[str, Any]] = {}
token_to_review_id: Dict[str, str] = {}
review_id_to_token: Dict[str, str] = {}
last_check_timestamp: Optional[datetime] = None


def get_short_token(review_id: str) -> str:
    """Generate or retrieve a safe 16-character token within Telegram 64-byte callback limit."""
    if review_id in review_id_to_token:
        return review_id_to_token[review_id]
    token = hashlib.sha256(review_id.encode("utf-8")).hexdigest()[:16]
    token_to_review_id[token] = review_id
    review_id_to_token[review_id] = token
    return token


def format_stars(rating: int) -> str:
    """Format star rating into emoji representation."""
    return "⭐" * rating if rating > 0 else "Puan belirtilmemiş"


@dp.message(CommandStart())
async def handle_start(message: Message) -> None:
    """Handle /start command from authorized administrator."""
    welcome_text = (
        "🛠️ *Tamircim Oto Tamir | Harita Yorum Asistanı*\n\n"
        "Hoş geldin Usta! Bu bot üzerinden Google Haritalar'daki işletme yorumlarını takip edebilir, "
        "Gemini ile esnaf üslubunda hazırlanan yanıt taslaklarını tek tıkla inceleyip haritada yayınlayabilirsin.\n\n"
        "Aşağıdaki menüden veya komutlardan dilediğin işlemi başlatabilirsin:\n"
        "• *📋 Bekleyen Yorumlar:* Yanıt bekleyen yorumları ve önerilen taslakları getirir.\n"
        "• *📊 İstatistikler:* Toplam yorum, ortalama puan ve yıldız dağılımını gösterir.\n"
        "• *🕒 Son Yorumlar:* En son gelen 5 yorumun durumunu listeler.\n"
        "• *⚙️ Sistem Durumu:* Otomatik tarama periyodunu ve çalışma durumunu gösterir."
    )
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="Markdown"
    )


@dp.message(F.text == "📋 Bekleyen Yorumlar")
@dp.message(Command("bekleyenler"))
async def handle_pending_reviews(message: Message) -> None:
    """Fetch unreplied reviews and display interactive approval cards."""
    status_msg = await message.answer("🔍 Harita yorumları taranıyor, lütfen bekleyin...")

    try:
        reviews = google_client.fetch_reviews(page_size=50)
        pending = [r for r in reviews if not r.is_replied]

        await status_msg.delete()

        if not pending:
            await message.answer(
                "✅ *Harika!* Şu anda Google Haritalar'da yanıt bekleyen yeni yorum bulunmuyor. "
                "Tüm müşterilerine zamanında dönüş yapılmış.",
                parse_mode="Markdown"
            )
            return

        await message.answer(
            f"🔔 Toplam *{len(pending)}* adet yanıt bekleyen yorum bulundu. Aşağıdan onaylayabilirsin:",
            parse_mode="Markdown"
        )

        for review in pending:
            draft = engine.generate_reply(
                customer_name=review.author_name,
                star_rating=review.star_rating,
                review_text=review.comment_text
            )

            token = get_short_token(review.review_id)
            review_cache[token] = {
                "review": review,
                "draft": draft
            }

            stars = format_stars(review.star_rating)
            comment_content = review.comment_text if review.comment_text.strip() else "*(Müşteri metin yazmadan sadece puan verdi)*"

            card_text = (
                f"👤 *Müşteri:* {review.author_name}\n"
                f"🌟 *Puan:* {stars} ({review.star_rating}/5)\n"
                f"💬 *Yorum:* {comment_content}\n\n"
                f"🤖 *Önerilen Hamdi Usta Cevabı:*\n"
                f"_{draft}_"
            )

            await message.answer(
                card_text,
                reply_markup=build_review_action_keyboard(token),
                parse_mode="Markdown"
            )

    except Exception as error:
        logger.error("Failed to fetch pending reviews: %s", error)
        try:
            await status_msg.edit_text(f"❌ Yorumlar alınırken bir hata oluştu: {error}")
        except Exception:
            await message.answer(f"❌ Yorumlar alınırken bir hata oluştu: {error}")


@dp.message(F.text == "📊 İstatistikler")
@dp.message(Command("istatistik"))
async def handle_statistics(message: Message) -> None:
    """Display overall Google Business review statistics."""
    status_msg = await message.answer("📊 İstatistikler hesaplanıyor...")

    try:
        stats = google_client.get_statistics()
        dist = stats.get("rating_distribution", {})

        stats_text = (
            "📈 *Tamircim Oto Tamir | Harita İstatistikleri*\n\n"
            f"⭐ *Genel Puan:* `{stats.get('average_rating', 0.0)} / 5.0`\n"
            f"📝 *Toplam Yorum:* `{stats.get('total_count', 0)}` adet\n"
            f"✅ *Yanıtlanan Yorumlar:* `{stats.get('replied_count', 0)}` adet\n"
            f"⏳ *Yanıt Bekleyen:* `{stats.get('pending_count', 0)}` adet\n\n"
            "*Yıldız Dağılımı:*\n"
            f"5 Yıldız: {dist.get(5, 0)} adet\n"
            f"4 Yıldız: {dist.get(4, 0)} adet\n"
            f"3 Yıldız: {dist.get(3, 0)} adet\n"
            f"2 Yıldız: {dist.get(2, 0)} adet\n"
            f"1 Yıldız: {dist.get(1, 0)} adet"
        )
        await status_msg.edit_text(stats_text, parse_mode="Markdown")

    except Exception as error:
        logger.error("Failed to load statistics: %s", error)
        await status_msg.edit_text(f"❌ İstatistikler hesaplanırken hata oluştu: {error}")


@dp.message(F.text == "🕒 Son Yorumlar")
@dp.message(Command("sonyorumlar"))
async def handle_recent_reviews(message: Message) -> None:
    """Display the most recent 5 customer reviews."""
    status_msg = await message.answer("🕒 Son yorumlar getiriliyor...")

    try:
        reviews = google_client.fetch_reviews(page_size=5)
        await status_msg.delete()

        if not reviews:
            await message.answer("Henüz kayıtlı yorum bulunamadı.")
            return

        lines = ["📋 *En Son Gelen 5 Yorum:*\n"]
        for idx, item in enumerate(reviews[:5], start=1):
            stars = format_stars(item.star_rating)
            status_tag = "✅ *Cevaplandı*" if item.is_replied else "⏳ *Bekliyor*"
            content = item.comment_text[:80] + "..." if len(item.comment_text) > 80 else (item.comment_text or "(Yorumsuz)")
            lines.append(
                f"*{idx}. {item.author_name}* ({stars})\n"
                f"Durum: {status_tag}\n"
                f"_{content}_\n"
            )

        await message.answer("\n".join(lines), parse_mode="Markdown")

    except Exception as error:
        logger.error("Failed to load recent reviews: %s", error)
        await status_msg.edit_text(f"❌ Son yorumlar alınırken hata oluştu: {error}")


@dp.message(F.text == "🔍 Yeni Yorumları Kontrol Et")
@dp.message(Command("tara"))
async def handle_check_now(message: Message) -> None:
    """Trigger manual re-scan for new reviews."""
    await handle_pending_reviews(message)


@dp.callback_query(F.data.startswith("approve:"))
async def handle_approve_callback(callback: CallbackQuery) -> None:
    """Approve and publish the drafted response directly to Google Maps."""
    token = callback.data.split(":", 1)[1]
    cached_data = review_cache.get(token)

    if not cached_data or "draft" not in cached_data:
        await callback.answer("Taslak verisi bulunamadı, lütfen listeyi yenileyin.", show_alert=True)
        return

    draft = cached_data["draft"]
    review: GoogleReviewItem = cached_data["review"]

    try:
        await callback.answer("Google Haritalar'a gönderiliyor...")
        success = google_client.post_reply(review_id=review.review_id, reply_text=draft)

        if success:
            review.is_replied = True
            review.reply_text = draft

            updated_card = (
                f"👤 *Müşteri:* {review.author_name}\n"
                f"🌟 *Puan:* {format_stars(review.star_rating)} ({review.star_rating}/5)\n"
                f"💬 *Yorum:* {review.comment_text or '*(Yorumsuz)*'}\n\n"
                f"✅ *Google Haritalar'da Yayınlandı:*\n"
                f"_{draft}_"
            )
            if callback.message:
                await callback.message.edit_text(updated_card, parse_mode="Markdown")
            await callback.answer("✅ Yanıt Google Haritalar'da başarıyla yayınlandı!", show_alert=True)
        else:
            await callback.answer("❌ Yanıt gönderilemedi. Lütfen tekrar deneyin.", show_alert=True)

    except Exception as error:
        logger.error("Failed to dispatch reply for review %s: %s", review.review_id, error)
        await callback.answer(f"Hata: {error}", show_alert=True)


@dp.callback_query(F.data.startswith("regen:"))
async def handle_regen_callback(callback: CallbackQuery) -> None:
    """Generate an alternative response draft using Gemini."""
    token = callback.data.split(":", 1)[1]
    cached_data = review_cache.get(token)

    if not cached_data:
        await callback.answer("Yorum verisi bulunamadı.", show_alert=True)
        return

    review: GoogleReviewItem = cached_data["review"]

    try:
        await callback.answer("Yeni cevap hazırlanıyor...")
        new_draft = engine.generate_reply(
            customer_name=review.author_name,
            star_rating=review.star_rating,
            review_text=review.comment_text
        )

        cached_data["draft"] = new_draft

        updated_card = (
            f"👤 *Müşteri:* {review.author_name}\n"
            f"🌟 *Puan:* {format_stars(review.star_rating)} ({review.star_rating}/5)\n"
            f"💬 *Yorum:* {review.comment_text or '*(Yorumsuz)*'}\n\n"
            f"🤖 *Yenilenen Hamdi Usta Cevabı:*\n"
            f"_{new_draft}_"
        )

        if callback.message:
            await callback.message.edit_text(
                updated_card,
                reply_markup=build_review_action_keyboard(token),
                parse_mode="Markdown"
            )
        await callback.answer("Yenilenen taslak hazır!")

    except Exception as error:
        logger.error("Failed to regenerate reply for token %s: %s", token, error)
        await callback.answer(f"Hata: {error}", show_alert=True)


@dp.callback_query(F.data.startswith("skip:"))
async def handle_skip_callback(callback: CallbackQuery) -> None:
    """Skip answering the review for now."""
    token = callback.data.split(":", 1)[1]
    cached_data = review_cache.get(token)
    author = cached_data["review"].author_name if cached_data else "Müşteri"

    if callback.message:
        await callback.message.edit_text(
            f"⏭️ *{author}* isimli müşterinin yorumu şimdilik pas geçildi.",
            parse_mode="Markdown"
        )
    await callback.answer("Yorum pas geçildi.")


@dp.message(F.text == "⚙️ Sistem Durumu")
@dp.message(Command("durum"))
async def handle_status_command(message: Message) -> None:
    """Display bot operating state and background monitor schedule."""
    check_str = last_check_timestamp.strftime("%d.%m.%Y %H:%M:%S") if last_check_timestamp else "Henüz yapılmadı"
    if settings.polling_interval_minutes % 60 == 0:
        frequency_str = f"Her {settings.polling_interval_minutes // 60} saatte bir"
    else:
        frequency_str = f"Her {settings.polling_interval_minutes} dakikada bir"

    status_text = (
        "⚙️ *Tamircim Oto Tamir | Sistem Durumu*\n\n"
        "🟢 *Bot Durumu:* Aktif & Çalışıyor\n"
        f"🔄 *Otomatik Tarama:* {'Açık' if settings.auto_notify_enabled else 'Kapalı'}\n"
        f"⏱️ *Tarama Sıklığı:* {frequency_str}\n"
        f"🕒 *Son Otomatik Kontrol:* `{check_str}`\n"
        f"👤 *Yetkili Yönetici ID:* `{settings.telegram_admin_chat_id}`"
    )
    await message.answer(status_text, parse_mode="Markdown")


async def background_review_monitor() -> None:
    """Periodically scan for new unreplied reviews and notify administrator."""
    global last_check_timestamp
    await asyncio.sleep(5)
    while True:
        try:
            if settings.auto_notify_enabled:
                last_check_timestamp = datetime.now()
                reviews = google_client.fetch_reviews(page_size=20)
                pending = [r for r in reviews if not r.is_replied]
                for review in pending:
                    token = get_short_token(review.review_id)
                    if token not in review_cache:
                        draft = engine.generate_reply(
                            customer_name=review.author_name,
                            star_rating=review.star_rating,
                            review_text=review.comment_text
                        )
                        review_cache[token] = {
                            "review": review,
                            "draft": draft
                        }
                        stars = format_stars(review.star_rating)
                        comment_content = review.comment_text if review.comment_text.strip() else "*(Müşteri metin yazmadan sadece puan verdi)*"
                        card_text = (
                            f"🔔 *Yeni Harita Yorumu Tespit Edildi!*\n\n"
                            f"👤 *Müşteri:* {review.author_name}\n"
                            f"🌟 *Puan:* {stars} ({review.star_rating}/5)\n"
                            f"💬 *Yorum:* {comment_content}\n\n"
                            f"🤖 *Önerilen Hamdi Usta Cevabı:*\n"
                            f"_{draft}_"
                        )
                        await bot.send_message(
                            chat_id=settings.telegram_admin_chat_id,
                            text=card_text,
                            reply_markup=build_review_action_keyboard(token),
                            parse_mode="Markdown"
                        )
        except asyncio.CancelledError:
            break
        except Exception as error:
            logger.warning("Background review monitor error: %s", error)

        await asyncio.sleep(settings.polling_interval_minutes * 60)


async def handle_health_check(request: web.Request) -> web.Response:
    """Respond to container health checks from cloud hosting platforms."""
    return web.json_response({
        "status": "online",
        "service": "g-comment-telegram-bot"
    })


async def handle_home_page(request: web.Request) -> web.Response:
    """Serve basic application landing page with privacy policy link."""
    html = (
        "<!DOCTYPE html><html lang='tr'><head><meta charset='utf-8'>"
        "<title>Tamircim Oto Tamir Yorum Asistanı</title></head>"
        "<body><h1>Tamircim Oto Tamir | Google Haritalar Yorum Asistanı</h1>"
        "<p>Bu uygulama, işletme sahibinin Google Business Profile yorumlarını "
        "yönetmesi ve yanıtlaması için geliştirilmiş özel bir Telegram botudur.</p>"
        "<p><a href='/privacy'>Privacy Policy / Gizlilik Politikası</a></p>"
        "</body></html>"
    )
    return web.Response(text=html, content_type="text/html")


async def handle_privacy_policy(request: web.Request) -> web.Response:
    """Serve privacy policy page for OAuth consent configuration."""
    html = (
        "<!DOCTYPE html><html lang='tr'><head><meta charset='utf-8'>"
        "<title>Gizlilik Politikası - Tamircim Oto Tamir</title></head>"
        "<body><h1>Gizlilik Politikası (Privacy Policy)</h1>"
        "<p>Bu uygulama yalnızca yetkili işletme sahibinin kendi Google Business "
        "Profile yorumlarını görüntülemek ve yanıtlamak için Google OAuth verilerine "
        "erişir. Üçüncü taraflarla hiçbir kullanıcı verisi paylaşılmaz veya satılmaz.</p>"
        "</body></html>"
    )
    return web.Response(text=html, content_type="text/html")


async def start_bot() -> None:
    """Start Telegram bot polling service and health check server."""
    logger.info("Starting Google Comment Telegram Bot...")
    app = web.Application()
    app.router.add_get("/", handle_health_check)
    app.router.add_get("/health", handle_health_check)
    app.router.add_get("/home", handle_home_page)
    app.router.add_get("/privacy", handle_privacy_policy)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=settings.port)
    await site.start()
    logger.info("Health check server listening on port %s", settings.port)

    monitor_task = asyncio.create_task(background_review_monitor())
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        monitor_task.cancel()
        await runner.cleanup()
        await bot.session.close()


def main() -> None:
    """CLI application entrypoint."""
    asyncio.run(start_bot())


if __name__ == "__main__":
    main()
