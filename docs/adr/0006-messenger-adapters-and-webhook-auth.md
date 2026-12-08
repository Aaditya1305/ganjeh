# 0006 — One adapter layer for Telegram and Bale; webhook authentication

- Status: accepted
- Date: 2026-12-08

## Context
Bale's bot API mirrors the Telegram Bot API (`https://tapi.bale.ai/bot<TOKEN>/METHOD`,
files at `/file/bot<TOKEN>/<path>`, case-insensitive method names) with differences
checked against https://docs.bale.ai on 2026-12-08:
- `setWebhook` accepts only `url` — there is **no `secret_token`**; webhook ports
  are limited to 443 and 88.
- Forwarded messages use `forward_from` / `forward_from_chat` / `forward_date`
  (Telegram moved to `forward_origin` in Bot API 7.0).
- `Voice` guarantees only `file_id` and `file_unique_id`.
- Bots can download files up to 20 MB; download links are valid for one hour.

## Decision
`MessengerAdapter` holds everything shared (HTTP client, parsing, sending, file
download); `TelegramAdapter` and `BaleAdapter` override only forward parsing and
webhook verification. Contract tests feed real-shaped updates from both platforms
and require the *same* `IncomingMessage` for the same intent.

Webhook authentication:
- Telegram: `X-Telegram-Bot-Api-Secret-Token` header, compared in constant time.
- Bale: a random secret as the last path segment (`/webhook/bale/<secret>`). The API
  access log and Caddy logs are disabled so the secret does not end up in logs.

Only private chats are processed; in groups the bot would archive other people's
messages.

## Consequences
Adding Eitaa or Rubika later means one small subclass plus fixtures. Polling mode
(`getUpdates`) works for both platforms and needs no public HTTPS — the default
for self-hosting.
