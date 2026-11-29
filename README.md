# Google Comment Telegram Bot

Interactive Telegram management bot for Google Maps and Google Business Profile customer reviews.

## Overview

This bot connects to the Google Business Profile API to monitor reviews for your business, uses Google Gemini to generate natural customer response drafts matching your business tone, and delivers interactive review approval cards directly to your Telegram chat.

## Features

- Telegram interactive approval interface: Accept & publish, regenerate draft, or ignore.
- Secure access restricted to authorized Telegram administrator Chat ID.
- Seamless Google Business Profile integration for fetching reviews and publishing replies.
- Gemini AI reply generation in Turkish esnaf tone.
- Ready for 24/7 cloud deployment via Docker on Render, Koyeb, or Google Cloud Run.

## Commands

- `/start` - Authenticate administrator and display welcome menu.
- `/bekleyenler` - Fetch pending reviews needing replies and show interactive draft response cards.
- `/istatistik` - Display rating summary and total review count.
- `/sonyorumlar` - Display recent reviews and current reply status.
- `/durum` - Display bot background monitor status and scan frequency.

## Continuous Execution

The bot includes an automatic background poller scanning for new customer reviews periodically (default every 3 hours / 180 minutes). When a new review is detected, an interactive approval notification card is immediately dispatched to your Telegram chat.

## Environment Variables

Configure your credentials in `.env` based on `.env.example`:

- `TELEGRAM_BOT_TOKEN` - Bot token obtained from BotFather.
- `TELEGRAM_ADMIN_CHAT_ID` - Telegram Chat ID of the authorized owner.
- `GEMINI_API_KEY` - Google Gemini API key.
- `GOOGLE_BUSINESS_ACCOUNT_ID` - Google Business account ID.
- `GOOGLE_BUSINESS_LOCATION_ID` - Google Business location ID.
- `GOOGLE_OAUTH_TOKEN_FILE` - Path to saved OAuth token json file.
- `GOOGLE_OAUTH_CLIENT_SECRETS_FILE` - Path to Google Cloud client secrets json file.
