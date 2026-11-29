# tg-image-bot

Posts 5 images of random Genshin Impact characters from Danbooru to a Telegram chat or
channel every hour, deletes the files afterwards, and remembers what it sent so nothing
repeats. Standard library only (Python 3.8+), built for low-resource free hosts.

```
cp .env.example .env        # fill in TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
python danbooru_tg_bot.py --check     # verify Telegram + Danbooru access
python danbooru_tg_bot.py --dry-run   # pick and download, send nothing
python danbooru_tg_bot.py --once      # one batch (for cron / schedulers)
python danbooru_tg_bot.py --loop      # one batch every INTERVAL_MINUTES
```

All options are documented at the top of `danbooru_tg_bot.py`. The default rating is `g`
(safe for work). `data/history.json` must persist between runs, otherwise images can repeat.

`.github/workflows/hourly.yml` runs the bot hourly on GitHub Actions and commits the
history back to the repo (add the two secrets first; a private repo is recommended).
