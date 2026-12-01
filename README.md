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
4. The bundled `hourly-post` workflow is currently disabled in repository settings. If you enable it, review its schedule first: the checked-in cron is every 12 minutes. Manual dispatch runs a **live post**, not a dry run. Use `python danbooru_tg_bot.py --dry-run` locally for a safe test.

When enabled, the workflow restores and saves posting history (`data/history.json`) through the **Actions cache**; it does not commit `data/` to the repository. GitHub may remove an unused cache after 7 days, so a long pause can reset history. A final step keeps only the newest three caches. The checked-in cron is `*/12 * * * *` (five scheduled runs per hour), not hourly. Change the cron before enabling if you want a different cadence. On a private repo, runs use included Actions minutes (see [Other controls](#other-controls)); public repos are free.

## Settings you can change (GitHub Variables)

Settings → Secrets and variables → Actions → **Variables** → New repository variable.
Unset or empty means the default. Changes apply on the next run, no code edits needed. The workflow passes only the variables listed in its `env:` block; advanced settings documented below are available in `.env` or server environment variables unless the workflow is updated to pass them.

This is the short version. **Every setting in every state (unset, empty, valid, invalid, out of range) is in the
[Complete settings reference](#complete-settings-reference) at the bottom.**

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
| `WALLPAPER_HOUR` | `9` | Time of the first drop: `9`, `06:30`, `6:30 am`, `18:45`. With several per day they are spread evenly (3/day at 06:30 = 06:30, 14:30, 22:30). |
| `WALLPAPER_SEND` | `both` | `both` = preview **photo** album, then the original **files** as a reply; `document` = only the original files. |
| `WALLPAPER_TYPE` | `pc` | `pc` = wide (about 16:9) or `mobile` = tall (about 9:16). |
| `WALLPAPER_COUNT` / `WALLPAPER_MAX_MB` / `WALLPAPER_MIN_PX` | `1` / `8` / `1920` | Images per drop, largest original accepted, minimum long side in pixels. Originals count against your host's traffic cap. |
| `BIRTHDAYS` | `1` | On a character's birthday the bot posts a solo spotlight album (`🎂 #Name`) once that day. `0` = off. Table: `BIRTHDAYS` in the script (Bennett's Feb 29 is used on Feb 28 in non-leap years). |
| `BIRTHDAY_HOUR` / `BIRTHDAY_IMAGES` | `8` / `5` | Time it is posted (same formats as `WALLPAPER_HOUR`, e.g. `08:15`), and how many images (1-10). |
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

## Scheduling, profiles and approvals

The current bot supports persistent scheduled slots, content profiles, a global daily posting cap, and optional manual approval. These controls are available through `.env` or server environment variables. The checked-in GitHub Actions workflow does not currently pass these variables to the script.

| Setting | Example | What it does |
|---|---|---|
| `SCHEDULE_SLOTS` | `08:00=genshin:5,13:00=characters:3,21:30=highres` | Runs a named profile at each local time; `:count` is optional. Duplicate times are ignored. |
| `QUIET_HOURS` | `23:30-07:00` | Suppresses scheduled posting during this local-time interval; overnight ranges work. Leave empty to disable. |
| `MISSED_SLOT_POLICY` | `skip` | What to do with slots already missed after startup: `skip`, `latest`, or `catchup`. |
| `DAILY_POST_LIMIT` | `20` | Global maximum posts per local day across supported posting paths. `0` means unlimited. |
| `ACTIVE_PROFILE` | `genshin` | Default profile outside an explicit schedule slot. Built-ins include `genshin`, `characters`, `landscapes`, and `highres`. |
| `APPROVAL_MODE` | `manual` | `auto` publishes normally; `manual` sends previews to configured admins for approval. Requires `ADMIN_USER_ID`. |

With `APPROVAL_MODE=manual`, admins can use `/approvals` to inspect previews, `/reconcile <id> delivered|retry|discard` to resolve an uncertain preview, and `/clearuncertain` to discard unresolved entries. Queue controls include `/queue`, `/retry`, `/retry uncertain`, and `/clearqueue`.

### Admin dashboard, HoYoLAB and backups

Set `ADMIN_USER_ID` to one or more numeric admin IDs to enable the private-DM dashboard. It includes `/start`, `/status`, `/stats`, `/schedule`, `/pause`, `/resume`, `/profiles`, `/setprofile`, `/config`, `/logs`, `/post`, `/wallpaper`, `/official`, `/backup`, and `/restore`.

HoYoLAB checks run in `--loop` mode. `HOYOLAB_OFFICIAL=1` enables the official feed; `HOYOLAB_BIRTHDAYS`, `HOYOLAB_CALENDARS`, `HOYOLAB_SPECIALS`, and `HOYOLAB_WALLPAPERS` control post types. `HOYOLAB_INTERVAL_MINUTES` sets the polling interval.

Optional Gist backups use `BACKUP_GIST_ID` and a GitHub token with the `gist` scope in `GITHUB_TOKEN`. `BACKUP_INTERVAL_HOURS` controls automatic backup frequency in loop mode; `/backup` and `/restore` are also available to admins. `BACKUP_CHAT_ID` can select a chat for backup ZIP delivery.

## Other controls

| I want to... | Do this |
|---|---|
| Change how often it posts | When enabled, edit the `cron:` line in `.github/workflows/hourly.yml`. The checked-in value is `*/12 * * * *` (every 12 minutes). Examples: hourly `"7 * * * *"`, every 2 hours `"7 */2 * * *"`, every 30 minutes `"*/30 * * * *"`. GitHub can start scheduled runs a few minutes late. |
| Enable scheduled posting | The workflow is currently disabled in repository settings. Enable `hourly-post` in the Actions tab only after confirming the cron and destination. |
| Post right now | Manual workflow dispatch runs `--once` and posts live. Use local `python danbooru_tg_bot.py --dry-run` to test without sending. |
| Pause / resume | Actions tab → hourly-post → "⋯" menu → Disable / Enable workflow. |
| Allow repeats again | Delete `data/history.json` from the repo. |
| Refresh the character list and gender cache | Delete `data/characters.json`. It rebuilds on the next run (and refreshes itself weekly). |
| Check the setup | Run locally: `python danbooru_tg_bot.py --check` (verifies the token, channel admin rights and Danbooru access). |

`INTERVAL_MINUTES` is **not** used by the GitHub Actions workflow. It applies to `--loop` on a server. The Actions cron controls how often `--once` runs; each run can publish a batch.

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

* **Wallpaper drops** run inside `--loop` after a batch, at `WALLPAPER_HOUR` (to the minute; the loop wakes every clock minute to check, so `06:30` means 06:30).
  With `WALLPAPER_SEND=both` the drop is two messages: an album of preview photos with the caption and hashtags, then an album of the original files replying to it. File names match the previews: `01_Furina_pc_3465603.jpg`, `02_HuTao_pc_9045607.jpg` ... (`<number>_<Name>_<pc|mobile>_<post id>`; the number is left out for a single wallpaper). The caption of the files lists the same numbers, so preview 02 is file 02.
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

---

## Complete settings reference

Every setting the bot reads, what its default is, what it accepts, and what happens in every other state.

### Where you can set them

| Where | When to use it | Rules |
|---|---|---|
| **Real environment variables** (a host's "Environment variables" page, `export X=...`) | Hosts with a variables page | They **win** over `.env`. Type values **without quotes** and **without `# comments`**: both are kept literally. |
| **`.env` file** next to `danbooru_tg_bot.py` | Hosts with a file manager, or running it yourself | One `KEY=value` per line. Quotes are optional. A `#` starts a comment, so `KEY=   # note` means empty. Values that themselves contain `#` (hashtags) must be quoted: `EXTRA_HASHTAGS="#anime #art"`. Start a line with `#` to comment it out. |
| **GitHub Variables / Secrets** | GitHub Actions runs | Only the settings listed in the `env:` block of `.github/workflows/hourly.yml` are passed through (see [below](#what-works-where)). |

### The states a setting can be in

| State | What happens |
|---|---|
| **Not set**, or **set but empty** (`KEY=` / a blank box) | The built-in default is used. Empty and unset are always treated the same. |
| **`none`** | Only for `REQUIRE_TAGS`, `EXCLUDE_TAGS` and `EXTRA_HASHTAGS`: means "deliberately empty". For `EXCLUDE_TAGS` this is the only way to remove the default list. |
| **Valid value** | Used as written. Text is case-insensitive. |
| **Number out of range** | Clamped to the nearest allowed value, no error. Example: `IMAGES_PER_RUN=50` becomes `10`, `0` becomes `1`. |
| **Not a number** where a number is expected | The default is used, no error. Example: `INTERVAL_MINUTES=hourly` means `60`. |
| **Unknown word** where a choice is expected | The default is used: `SEND_AS`, `GENDER`, `WALLPAPER_TYPE`. `RATING` is stricter: an unknown value logs a warning and uses `g`, never "everything". |
| **Yes/no switch, default ON** (`ARTIST_CREDIT`, `BIRTHDAYS`) | Turned off **only** by `0`, `false`, `no` or `off`. Any other value leaves it on. |
| **Yes/no switch, default OFF** (`STRICT_CHARACTER`, `INDEX_POSTS`, `INDEX_PIN`, `SELF_UPDATE`) | Turned on **only** by `1`, `true`, `yes` or `on`. Any other value leaves it off. |

### Required

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | none | Token from @BotFather, like `123456:ABC...` | Missing or empty: the bot prints "Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID" and exits (except `--dry-run`). A wrong token gives a Telegram "Unauthorized" error. The token is replaced by `***` in logs. Some hosts also pass it as `BOT_TOKEN`, `TELEGRAM_TOKEN` or `TOKEN`; the bot only reads `TELEGRAM_BOT_TOKEN`. |
| `TELEGRAM_CHAT_ID` | none | `@channelname` (public), or a number: `-100...` for private channels and supergroups, a positive number for your own chat | Missing or empty: same exit as above. A wrong id gives "chat not found". For a channel the bot must be an **admin** with "Post messages". |

### Running

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `RUN_MODE` | empty (one batch, then exit) | `loop` | Only `loop` is recognised, and only when no flag (`--once`, `--loop`, ...) is on the command line. Anything else is ignored. Needed on hosts whose start command you can't edit. |
| `INTERVAL_MINUTES` | `60` | `1` to `1440` | Clamped. Only used in loop mode. On GitHub Actions the `cron:` line decides instead. |
| `IMAGES_PER_RUN` | `5` | `1` to `10` (Telegram's album limit) | Clamped. If fewer characters or posts qualify, a smaller batch is sent. |
| `GENDER_MAX_STREAK` | `2` | `0` to `100` | In random-gender mode, avoid more than this many consecutive batches of the same gender. `0` disables the cap. |
| `TZ` | the server's zone, usually UTC | A zone name like `Asia/Kolkata` | An invalid name silently means UTC. Affects log times and wallpaper, birthday, and scheduled-slot times. Best set as a real environment variable, but `.env` works too. |
| `SCHEDULE_SLOTS` | empty | Comma, semicolon, or newline-separated `HH:MM=profile[:count]` entries, e.g. `08:00=genshin:5,13:00=characters:3` | Times must be unique and valid. Slots use local time. An omitted/invalid count uses the normal batch count. |
| `QUIET_HOURS` | empty (off) | `HH:MM-HH:MM`, e.g. `23:30-07:00` | Local-time posting pause; overnight ranges are supported. Invalid/equal endpoints disable it. |
| `MISSED_SLOT_POLICY` | `skip` | `skip`, `latest`, `catchup` | Controls past slots when the scheduler initializes for a day. Invalid values become `skip`. |
| `DAILY_POST_LIMIT` | `0` (unlimited) | `0` to `500` | Global daily posting cap. |
| `PORT` | unset | `1` to `65535` | Unset, `0` or not a number: no web page. If set, the bot serves a tiny "ok" page there (for hosts that need an open port or an uptime pinger). Most hosts set it for you. |
| `DATA_DIR` | `data` next to the script | A folder path | Holds `history.json` (what was sent, so nothing repeats), `characters.json` (cache), `state.json` (daily-post markers) and `tmp/` (images, deleted after every batch). Use an **absolute path** on hosts, since relative paths depend on where the process starts. It must be on storage that survives restarts, or images can repeat. |

### What gets posted

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `ACTIVE_PROFILE` | `genshin` | Built-in profile name such as `genshin`, `characters`, `landscapes`, or `highres` | Sets the default profile. Schedule slots can select a profile; admins can use `/profiles` and `/setprofile`. |
| `APPROVAL_MODE` | `auto` | `auto`, `manual` | `manual` sends each candidate as an admin preview; set `ADMIN_USER_ID` to enable the dashboard and approval actions. |
| `RATING` | `g` | `g`, `s`, `q`, `e`; a list like `g,s` or `g s`; words `safe`/`sfw`/`general`/`sensitive`/`questionable`/`explicit`; or `any` / `all` | Unset or empty: `g` (safe). Nothing valid (a typo): warning and `g`. `any` is the only way to allow every rating. |
| `SEND_AS` | `photo` | `photo`, `document` | Other: `photo`. `photo` = compressed preview (max 10 MB, best album grid). `document` = the original file, uncompressed, bigger and shown as files. |
| `GENDER` | `random` | `random`, `female`, `male`, `any` | Other: `random`. `random`: each batch is all-female **or** all-male. `female` / `male`: always that gender. `any`: mixed. It applies to the **character**, so gender-bent art of a character is still allowed. If fewer than `IMAGES_PER_RUN` characters have the chosen gender, it falls back to `any`. |
| `FEMALE_CHANCE` / `MALE_CHANCE` | `65` / unset | `0` to `100` | In `GENDER=random`, set the chance of female batches. `FEMALE_CHANCE` takes precedence; otherwise `MALE_CHANCE` is converted to the equivalent female chance. |
| `GENDER_OVERRIDES` | empty | `kachina=female, xiao=male` (separate with `,` `;` or new lines) | Entries whose value isn't `male` or `female` are ignored. A name that matches no character logs a warning. Fixes wrong guesses without touching the cache. |
| `MIN_SCORE` | `5` | Whole number, `-1000` or more | Not a number: `5`. Posts scoring below it are skipped. Try `30` for better art. |
| `MIN_POSTS` | `500` | Whole number, `0` or more | Not a number: `500`. Characters with fewer Danbooru posts are skipped (the log lists them). Lower it to include rarer characters. Changing it rebuilds the character cache. |
| `REQUIRE_TAGS` | `solo` | Tags separated by spaces or commas, e.g. `solo long_hair` | Unset or empty: `solo`. `none`: nothing required. `-tag` means "must not have it". Entries with `:` (like `rating:g`) are ignored with a warning (use `RATING`). Checked locally, so Danbooru's 2-tag limit doesn't apply. A rare combination can leave a batch short. |
| `EXCLUDE_TAGS` | `ai-generated,ai-assisted,comic,4koma,3koma,2koma` | Tags separated by spaces or commas | Unset or empty: the default list. **Your list replaces the default**, so include those names again if you still want them excluded. `none`: exclude nothing. |
| `STRICT_CHARACTER` | off | `1`, `true`, `yes`, `on` | On: reject posts that also tag a different character (cameos, group art). |
| `SCORE_WEIGHT` | `1` | A number | `0` or negative: pure random. `1`: gentle preference for higher-scored posts. `2`: strong preference. Not a number: `1`. |
| `MIN_ASPECT` / `MAX_ASPECT` | `0.6` / `1.2` | Numbers (width ÷ height) | Not a number: the default. **If min is larger than max, no image can qualify** and every batch comes up empty. Keeps the album grid tidy. |
| `MAX_MB` | `10` | A number (decimals allowed), at least `0.1` | Not a number: `10`. Bigger files are skipped. With `SEND_AS=photo` it is capped at 10 (Telegram's limit). |

### Characters

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `CHARACTERS` | empty (everyone) | Names or Danbooru tags separated by **commas only**, e.g. `furina, hu tao, xiao` | Spaces inside a name are fine. Names that match no valid tag are skipped (see the log). With fewer names than `IMAGES_PER_RUN` you get a smaller batch. Changing it rebuilds the character cache. |
| `CHARACTER_TAGS` | empty | `name=tag1\|tag2; other=tag3` (entries split by `;` or new lines) | Adds tags to a known character, or adds a new one. An entry without `=` uses the name's usual tag. Your tags are merged with the built-in ones (e.g. Tsaritsa, Capitano). Tags that don't exist or are under `MIN_POSTS` are skipped. |
| `FAVORITES` | empty (off) | `furina=3, hu tao=2, xiao` | Weight defaults to `1`; a weight that isn't a number is `1`; `0` or negative disables that name. A favorite only counts when it is in that batch's character pool (right gender, allowed by `CHARACTERS`). |
| `FAVORITES_CHANCE` | `65` | `0` to `100` (percent of batches) | Clamped; not a number: `65`. `0` never, `100` every batch. |
| `FAVORITES_MIN` | `1` | `0` to `10` | Favorites per favorite-batch is random between `FAVORITES_MIN` and `FAVORITES_MAX`. |
| `FAVORITES_MAX` | half of `IMAGES_PER_RUN`, at least `1` | `0` to `10` | `0` means no favorites even when the chance hits. Also capped by `IMAGES_PER_RUN` and by how many favorites are eligible. |

### Captions

The caption is one line of character hashtags (`#HuTao #Furina ...`), the series hashtag added automatically (`#genshin_impact`) when that series is in the album, and optional artist credits.

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `EXTRA_HASHTAGS` | empty | Text like `#anime #art` | Empty and `none` both mean nothing extra. Added to **every** album. In `.env` it must be quoted; in a host's variables page, no quotes. |
| `ARTIST_CREDIT` | on | `0`, `false`, `no`, `off` to turn off | Any other value keeps it on. Adds artist links under the hashtags. |

### Wallpaper drops (loop mode only)

Uncompressed original files, posted as documents, at or after the set hour (checked after each batch, so the real time is the first batch at or after the hour).

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `WALLPAPER_PER_DAY` | `1` | `0` to `6` | `0` turns the feature off. With `2` or more the drops are spread evenly through the day starting at `WALLPAPER_HOUR` (`2` with hour `9` means 09:00 and 21:00). Not a number: `1`. |
| `WALLPAPER_HOUR` | `9` | A time in your `TZ`: `9`, `06:30`, `6:30 am`, `6:30pm`, `18:45`, `12 am` (midnight) | Not a time (`25`, `7:99`, text): warning and `09:00`. Despite the name it takes minutes too. |
| `WALLPAPER_SEND` | `both` | `both`, `document` | `both`: preview photos (Danbooru's sample size, always a valid Telegram photo) plus the original files with matching names. `document`: originals only. Other: `both`. |
| `WALLPAPER_TYPE` | `pc` | `pc` (wide), `mobile` (tall) | Other: `pc`. |
| `WALLPAPER_COUNT` | `1` | `1` to `5` | Images per drop. |
| `WALLPAPER_MAX_MB` | `8` | A number | Larger originals are skipped. |
| `WALLPAPER_MIN_PX` | `1920` | `0` to `20000` | The long side must be at least this many pixels. |

### Birthdays (loop mode only)

On a character's in-game birthday the bot posts a solo spotlight album, for characters in your pool (`CHARACTERS`, `MIN_POSTS`).

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `BIRTHDAYS` | on | `0`, `false`, `no`, `off` to turn off | Any other value keeps it on. |
| `BIRTHDAY_HOUR` | `8` | Same time formats as `WALLPAPER_HOUR` (`8`, `08:15`, `8:15 am`) | Not a time: warning and `08:00`. Posted at that minute (loop) or by the first run at or after it (`--once`). |
| `BIRTHDAY_IMAGES` | `5` | `1` to `10` | Clamped. |
| `BIRTHDAY_MESSAGE` | `🎂 Happy Birthday, {name}! 🎉` | First line of the birthday album caption. `{name}` and `{date}` (e.g. `November 30`) are filled in. |

### HoYoLAB official posts (loop mode)

| Setting | Default | What it controls |
|---|---|---|
| `HOYOLAB_OFFICIAL` | `1` | Master switch for official HoYoLAB feed checks. |
| `HOYOLAB_BIRTHDAYS` | `1` | Official birthday art and quote cards. |
| `HOYOLAB_CALENDARS` | `1` | Monthly calendar wallpapers. |
| `HOYOLAB_SPECIALS` | `1` | Holiday and event artwork. |
| `HOYOLAB_WALLPAPERS` | `1` | Official wallpaper series packs. |
| `HOYOLAB_UID` | `1015537` | HoYoLAB account UID to monitor. |
| `HOYOLAB_INTERVAL_MINUTES` | `60` | Poll interval in loop mode; minimum 5 minutes. |

### Admin dashboard and backups

| Setting | Default | What it controls |
|---|---|---|
| `ADMIN_USER_ID` | empty | Comma-separated numeric Telegram user IDs allowed to use the private admin dashboard. |
| `BACKUP_GIST_ID` | empty | Private GitHub Gist used for backup/restore. |
| `GITHUB_TOKEN` | empty | GitHub token with Gist scope; keep it secret. |
| `BACKUP_GIST_FILE` | `bot_backup.json` | Filename used inside the Gist. |
| `BACKUP_INTERVAL_HOURS` | `12` | Automatic backup interval in loop mode. |
| `BACKUP_CHAT_ID` | empty | Optional destination for backup ZIP delivery; otherwise sent to an admin. |
| `MAX_HISTORY` | `50000` | Maximum saved post IDs and hashes before old entries are trimmed. |

### Index posts (loop mode, or `--post-index`)

Pinned-style "Female / Male / Other" posts listing the character hashtags, kept up to date when the character list changes.

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `INDEX_POSTS` | off | `1`, `true`, `yes`, `on` | Any other value leaves it off. |
| `INDEX_MESSAGE_IDS` | empty | Message ids like `101,102,103` (any run of digits counts as an id) | After the first index post the log prints `[INDEX] ... ids: ...`. Put those here so a redeploy that wipes `data/` **edits** the old posts instead of posting new ones. |
| `INDEX_PIN` | off | `1`, `true`, `yes`, `on` | Pins the first index post when it is created. |

### Updates and Danbooru access

| Setting | Default | Valid values | Other states and notes |
|---|---|---|---|
| `SELF_UPDATE` | off | `1`, `true`, `yes`, `on` | For hosts without git. Downloads the newest script at start (and while looping), checks it compiles, keeps the old one as `.bak`, restarts. See [self-update](#hosts-without-git-self-update-self_update1). |
| `SELF_UPDATE_HOURS` | `6` | A number of hours | `0` means check only at start. Not a number: `6`. |
| `SELF_UPDATE_URL` | this repo's `main` file | An https URL of the script | Use a fork, or a commit URL to freeze a version. |
| `DANBOORU_LOGIN` + `DANBOORU_API_KEY` | empty | Your Danbooru username and API key | **Both** are needed. With only one set, the bot stays anonymous. Only useful if Danbooru blocks or rate-limits your host. |

### For testing only

| Setting | Default | Notes |
|---|---|---|
| `DANBOORU_URL` | `https://danbooru.donmai.us` | Point at a different Danbooru-compatible server. Leave unset. |
| `TELEGRAM_API` | `https://api.telegram.org` | Point at a different Bot API server. Leave unset. |

### What works where

| Feature | Loop mode (`--loop` / `RUN_MODE=loop`, on a server) | One batch per start (`--once`, cron, GitHub Actions) |
|---|---|---|
| Regular albums, favorites, filters, captions | yes | yes |
| `INTERVAL_MINUTES` | yes | ignored (the scheduler decides) |
| Wallpaper drops, birthdays, index posts | yes | no (use `--wallpaper pc`, `--post-index` by hand) |
| `SELF_UPDATE` at start | yes | yes |
| `SELF_UPDATE_HOURS` re-checks | yes | no |
| `RUN_MODE` | needed on hosts without `--loop` | not used |

The bundled GitHub Actions workflow passes through only: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `DANBOORU_LOGIN`, `DANBOORU_API_KEY`, `IMAGES_PER_RUN`, `RATING`, `SEND_AS`, `GENDER`, `MIN_SCORE`, `REQUIRE_TAGS`, `EXCLUDE_TAGS`, `EXTRA_HASHTAGS`, `MIN_ASPECT`, `MAX_ASPECT`, `CHARACTERS`, `MIN_POSTS`, `MAX_MB` and `CHARACTER_TAGS`. To use another setting there (for example `FAVORITES` or `ARTIST_CREDIT`), add a line for it to the `env:` block of the workflow.

### Common mistakes

- **Quotes or `# comments` in a host's variables page.** They are not removed there, so they become part of the value. Only `.env` files strip them.
- **Spaces instead of commas in `CHARACTERS`.** Names are split on commas only, so `furina hu tao` is one unknown name. Write `furina, hu tao`.
- **`MIN_ASPECT` bigger than `MAX_ASPECT`.** Nothing qualifies and every batch is empty.
- **Your own `EXCLUDE_TAGS` replaces the default list.** Re-add `ai-generated` and the others if you still want them excluded.
- **Sample values copied from `.env.example`.** Lines like `FAVORITES=furina=3, hu tao=2` there are examples; set only what you want.
- **Wallpapers, birthdays or index posts "not happening".** They run only in loop mode. A one-shot run (`--once`, GitHub Actions) never posts them.
- **`data/` on a disk that gets wiped.** History is lost and images can repeat. Use persistent storage for `DATA_DIR`.

`python danbooru_tg_bot.py --birthday NAME` posts that character's birthday spotlight right now (e.g. `--birthday kaeya`), handy for testing or catching up a missed one.


