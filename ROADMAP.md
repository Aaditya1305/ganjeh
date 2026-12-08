# Roadmap

Ganjeh v0.1.0 is the messenger MVP. Next, roughly in order. Each line links to its
issue once filed; comments and PRs welcome.

## v0.2 — reach
- **Browser extension (Manifest V3)**: save the current page or selected text; a side
  panel to search the archive; a free *keyboard-layout fixer* that turns text typed on the
  wrong layout (`sghl` -> `سلام`) back into Persian.
- **Web app (PWA)**: search, browse by tag/date, edit items; authenticated with a one-time
  login link from the bot.
- **Persian OCR** for screenshots and scanned PDFs.
- Link Telegram and Bale accounts into one archive.

## v0.3 — integrations
- **MCP server** so desktop assistants can search a user's archive (read-only, per-user token).
- Smarter reminders: recurring («هر ماه ۵ام»), snooze buttons.
- Budget categories and alerts on top of bank transactions.

## Later
- Mobile app; Eitaa/Rubika adapters if their bot APIs allow it.
- Larger embedding models (bge-m3, multilingual-e5-base) evaluated on the benchmark.
- Grow the benchmark with community-contributed queries and graded relevance.

## Not planned
- Reading users' private chats or groups. Ganjeh only sees what you send to it.
