# tg-image-bot

Posts images of random Genshin Impact characters from Danbooru to a Telegram chat or channel
on a schedule, deletes the files afterwards, and remembers what it sent so nothing repeats.
Python standard library only (3.8+), built for low-resource free hosts.

Each batch is **one album with one hashtag caption**, from **different characters**, and is
**all-female or all-male** (never mixed). Example caption:
`#Mualani #HuTao #Citlali #Kirara #genshin_impact #GenshinImpact`

## Quick start (GitHub Actions, no server)

1. Create a bot with @BotFather and copy its token.
2. Add the bot as an **admin** of your channel with "Post messages" permission.
   Private channels need the numeric chat id (`-100...`); public ones can use `@channelname`.
3. In the repo: Settings → Secrets and variables → Actions → **Secrets**:
   `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
4. Actions tab → **hourly-post** → **Run workflow** to test. After that it runs by itself.

The workflow commits `data/history.json` back to the repo so nothing is posted twice. Use a
private repo.

## Settings you can change (GitHub Variables)

Settings → Secrets and variables → Actions → **Variables** → New repository variable.
Unset or empty means the default. Changes apply on the next run, no code edits needed.

| Variable | Default | What it does |
|---|---|---|
| `IMAGES_PER_RUN` | `5` | Images per batch, 1 to 10 (Telegram's album limit). |
| `GENDER` | `random` | `random`: each batch is all-female or all-male. `female` / `male`: always that one. `any`: no restriction. Applies to the *character*, so gender-bent art of a character is still allowed. |
| `RATING` | `g` | `g` safe, `s` sensitive, `q` questionable, `e` explicit. Combine with commas (`g,s`) or use `any` for everything. |
| `SEND_AS` | `photo` | `photo`: compressed preview, best-looking album grid. `document`: original file, uncompressed. |
| `MIN_SCORE` | `5` | Skip posts scored below this. Raise it (e.g. `30`) for higher quality. |
| `REQUIRE_TAGS` | `solo` | Tags every image must have, space or comma separated, as many as you like. Checked locally, so Danbooru's 2-tag limit doesn't apply. `none` = no requirement. `-tag` counts as an exclude; metatags like `rating:g` are ignored (use `RATING`). Very rare combinations can leave a batch short. |
| `EXCLUDE_TAGS` | `ai-generated,ai-assisted,comic,4koma,3koma,2koma` | Tags that disqualify an image. `none` = exclude nothing. |
| `EXTRA_HASHTAGS` | empty | Extra hashtags added to **every** album. The series hashtag (`#genshin_impact`, `#chainsaw_man`, ...) is added automatically from the character's Danbooru tag, only when that series is in the album, so you normally don't need this. |
| `MIN_ASPECT` / `MAX_ASPECT` | `0.6` / `1.2` | Allowed width/height range. Keeps the album grid tidy; widen it to allow tall or wide images. |
| `CHARACTERS` | all roster characters | Restrict to specific characters, comma separated, e.g. `furina, hu tao, xiao`. List at least `IMAGES_PER_RUN` of them, and at least that many of one gender if `GENDER` isn't `any`. Raw Danbooru tags like `furina_(genshin_impact)` also work. |
| `CHARACTER_TAGS` | built-in aliases | Add extra Danbooru tags for a character, or add a new character. Format: `name=tag1\|tag2; other name=tag3` (separate entries with `;` or new lines). See below. |
| `STRICT_CHARACTER` | `0` | `1` = only accept posts whose character tags are just the picked character, so group art and background cameos (e.g. a Kaeya portrait inside an Amber picture) are skipped. |
| `GENDER_OVERRIDES` | empty | Fix wrong gender guesses: `kachina=female, xiao=male`. Applied on top of the cached guesses, no cache refresh needed. |
| `SCORE_WEIGHT` | `1` | Higher-scored posts are picked more often (weight = score^this). `0` = all candidates equally likely; `0.5` gentle, `2` strong. No extra API calls. |
| `ARTIST_CREDIT` | `1` | `1` = add a `🎨 artist` line under the hashtags; each name links to the post on Danbooru. `0` = off. |
| `WALLPAPER_PER_DAY` | `1` | Uncompressed wallpaper **documents** sent this many times a day (`0` = off, max 6). Drops use your local time (set `TZ`). |
| `WALLPAPER_HOUR` | `9` | Local hour of the first drop; with several per day they are spread evenly (e.g. 3/day at 9 = 01:00, 09:00, 17:00). |
| `WALLPAPER_TYPE` | `pc` | `pc` = wide (about 16:9) or `mobile` = tall (about 9:16). |
| `WALLPAPER_COUNT` / `WALLPAPER_MAX_MB` / `WALLPAPER_MIN_PX` | `1` / `8` / `1920` | Images per drop, largest original accepted, minimum long side in pixels. Originals count against your host's traffic cap. |
| `BIRTHDAYS` | `1` | On a character's birthday the bot posts a solo spotlight album (`🎂 #Name`) once that day. `0` = off. Table: `BIRTHDAYS` in the script (Bennett's Feb 29 is used on Feb 28 in non-leap years). |
| `BIRTHDAY_HOUR` / `BIRTHDAY_IMAGES` | `8` / `5` | Local hour it is posted, and how many images (1-10). |
| `INDEX_POSTS` | `0` | `1` = keep Female / Male / Other `#hashtag` index posts in the chat up to date (edited when characters change). |
| `INDEX_MESSAGE_IDS` | empty | Ids of existing index posts (printed in the log as `[INDEX] ... ids: ...`). Set this so a redeploy edits them instead of posting new copies. |
| `INDEX_PIN` | `0` | `1` = pin the first index post when it is created. |
| `TZ` | server time (UTC) | e.g. `Asia/Kolkata`: timezone for log times, wallpaper hours and birthdays. |
| `FAVORITES` | empty | Characters to show up more often, e.g. `furina=3, xiao, hu tao=2` (`=weight`, default 1; higher = picked more often among favorites). Each batch gets a random number of them and the rest of the album comes from the normal pool. Does not restrict the pool (that is `CHARACTERS`). |
| `FAVORITES_CHANCE` | `65` | Percent of batches that include any favorites. `50` = half the batches are all-normal. |
| `FAVORITES_MIN` / `FAVORITES_MAX` | `1` / half the album | Favorites per batch is a random number in this range. Only favorites matching the batch's gender are used. |
| `MIN_POSTS` | `500` | Skip characters with fewer Danbooru posts than this. Lower it to include rarer characters. |
| `MAX_MB` | `10` | Skip files larger than this. Telegram photos are capped at 10 MB. |

`CHARACTERS`, `CHARACTER_TAGS`, `MIN_POSTS` and `MAX_MB` are also read from **Secrets** if you prefer to keep them
there (Variables win if both exist).

### Characters with several tags (`CHARACTER_TAGS`)

Some characters are tagged on Danbooru in more than one way. The bot treats them as **one
character** and picks one of their tags at random each time (a hashtag still shows the single
name). Built in already: Tsaritsa (`anastasya_(genshin_impact)`, `tsaritsa_(genshin_impact)`) and
Capitano (`il_capitano_(genshin_impact)`, `capitano_(genshin_impact)`).

Your entries are **added** to the built-in ones. Tags that don't exist or have fewer than
`MIN_POSTS` posts are skipped automatically (the run log lists them).

```
CHARACTER_TAGS = hu tao=hutao_(genshin_impact); lumine=lumine_(genshin_impact)|traveler_(genshin_impact)
```

- `name=tagA|tagB` adds those tags to that character (the usual `name_(genshin_impact)` tag
  stays too if the character is in the roster).
- A name that isn't in the roster is added as a **new character** using only the tags you give.
- With multi-line values, put one entry per line.
- Changing it refreshes the character cache on the next run.

## Secrets

| Secret | Required | Notes |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | yes | From @BotFather. |
| `TELEGRAM_CHAT_ID` | yes | `@channelname` or numeric id (`-100...`). |
| `DANBOORU_LOGIN` | no | Your Danbooru **username**. Only needed if Danbooru blocks or rate-limits GitHub's servers. |
| `DANBOORU_API_KEY` | no | Danbooru profile → API Keys. Use together with `DANBOORU_LOGIN`. |

## Other controls

| I want to... | Do this |
|---|---|
| Change how often it posts | Edit the `cron:` line in `.github/workflows/hourly.yml`. Hourly `"7 * * * *"`, every 2 hours `"7 */2 * * *"`, every 30 min `"*/30 * * * *"`. GitHub's minimum is 5 minutes and runs may start a few minutes late. |
| Post right now | Actions tab → hourly-post → Run workflow. |
| Pause / resume | Actions tab → hourly-post → "⋯" menu → Disable / Enable workflow. |
| Allow repeats again | Delete `data/history.json` from the repo. |
| Refresh the character list and gender cache | Delete `data/characters.json`. It rebuilds on the next run (and refreshes itself weekly). |
| Check the setup | Run locally: `python danbooru_tg_bot.py --check` (verifies the token, channel admin rights and Danbooru access). |

`INTERVAL_MINUTES` is **not** used on GitHub Actions. It only applies to `--loop` on a server;
with `--once` the scheduler decides how often the script runs.

## Running it on a server instead

```
cp .env.example .env                  # fill in TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
python danbooru_tg_bot.py --check     # verify Telegram + Danbooru access
python danbooru_tg_bot.py --dry-run   # pick and download, send nothing, record nothing
python danbooru_tg_bot.py --once      # one batch (for cron / schedulers)
python danbooru_tg_bot.py --loop      # one batch every INTERVAL_MINUTES (default 60)
```

All settings above work as environment variables or in `.env`. Keep `data/` on a persistent
disk, otherwise history is lost on restart and images can repeat. Set `PORT` to serve a tiny
"ok" page for hosts that need an open port or an uptime pinger.

## How it works

- Picks `IMAGES_PER_RUN` different characters, asks Danbooru for random posts of each
  (character tag + rating = 2 tags), then applies your other filters locally.
- Downloads to a temp folder, uploads in one `sendMediaGroup` call (streamed from disk, low
  RAM), then deletes the files. Leftovers from a crashed run are wiped on the next start.
- Only `data/history.json` (~15 bytes per image) and `data/characters.json` are kept.


### Extras: wallpapers, birthdays, index

* **Wallpaper drops** run inside `--loop` after a batch, at or after `WALLPAPER_HOUR` (checked every `INTERVAL_MINUTES`).
  Test one now with `python danbooru_tg_bot.py --wallpaper pc` (or `mobile`).
* **Birthdays** use the in-game profile dates. Characters whose date could not be confirmed are not in the table.
* **Index posts**: `python danbooru_tg_bot.py --post-index` publishes them once; with `INDEX_POSTS=1` they are refreshed
  automatically when the character list changes.
* **Redeploys and `data/state.json`**: the "already posted today" markers live in `data/`. If your host wipes `data/` on a
  redeploy, the bot assumes that anything scheduled for an hour that has already passed today was posted, so a redeploy never
  causes an immediate extra wallpaper or birthday album (the cost: a redeploy after the posting hour can skip that day's one).

### Hosts where you can't edit the start command (Pterodactyl-style panels)

If the panel runs `python danbooru_tg_bot.py` with no arguments and has no place for custom environment variables:

1. Copy `.env.example` to `.env` next to the script (File Manager) and fill in `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
2. Keep `RUN_MODE=loop`, which makes the bot behave like `--loop` when started without arguments.
3. Set `TZ` (e.g. `Asia/Kolkata`) in the same file for local log times.

`.env` is git-ignored, so `git pull` on start never overwrites it, and `data/` (history, cache) stays on the server's disk.

### Hosts without git: self-update (`SELF_UPDATE=1`)

Panels whose "Auto update" only works when a `.git` folder exists (for example when the install step doesn't clone
the repo) can't pull new code. With `SELF_UPDATE=1` in `.env` the bot updates itself using only Python's standard library:

- **At every start**, and then every `SELF_UPDATE_HOURS` (default 6, `0` = start only) while `--loop` runs, it downloads
  the newest `danbooru_tg_bot.py` from this repo's `main` branch, replaces its own file, and restarts itself.
- **Safe by design:** the download must look like this script and must compile, the previous file is kept as
  `danbooru_tg_bot.py.bak` (rename it back to roll back), and any problem (no network, bad file) just keeps the current version.
- **`SELF_UPDATE_URL`** points it somewhere else, e.g. a fork, or a tag/commit URL to freeze a version.
- **Trust:** it runs whatever is on that URL. Only enable it if nobody but you can push to the repo (use 2FA on GitHub).
- Settings in `.env` are re-read after every update, so new options just work. Upload the script by hand **once** to
  get the first version that contains this feature; after that it keeps itself current.
