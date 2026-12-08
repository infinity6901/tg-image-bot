# Universal Danbooru Telegram Bot

A Python bot that discovers images from Danbooru and other booru/wallpaper sources and publishes them to a Telegram chat or channel. It can run as a one-shot job or as a long-running scheduler, and it supports character rosters, arbitrary tag themes, content profiles, manual approval, wallpaper drops, birthday posts, HoYoLAB official posts, backups, an admin dashboard, and optional reverse image search.

The project is `danbooru_tg_bot.py`. It uses only the Python standard library; there is no `pip install` step and no database server. The minimum supported version is Python 3.8.

> **Content and licensing:** Danbooru is a third-party site, and its posts can have different ratings and creator restrictions. Choose rating filters carefully, respect the artists’ terms, and ensure your Telegram destination and audience are appropriate. The bot does not grant rights to repost images.

## Features

- Pulls random, filtered Danbooru posts and avoids posts already recorded in local history.
- Can also fetch from Yande.re, Konachan, Gelbooru, and Wallhaven, with separate source lists for regular posts and wallpapers.
- Supports Genshin defaults, auto-discovered series rosters, custom character tags, and general search tag themes.
- Builds Telegram albums of up to 10 images, or sends individual documents.
- Filters by rating, score, required/excluded tags, aspect ratio, size, and optionally character exclusivity.
- Supports weighted favorite characters, gender selection, and custom gender overrides.
- Offers persistent named profiles and scheduled posting slots with quiet hours, missed-slot policies, and daily limits.
- Can require manual admin approval before publishing.
- Can schedule PC/mobile wallpaper drops, character birthdays, channel hashtag indexes, and HoYoLAB official content.
- Includes a Telegram admin DM dashboard, durable retry queues, delivery uncertainty tracking, data backups, and restore options.
- Optional SauceNAO and trace.moe reverse image search, with per-user keys and filters, caching, spoiler tags, and Telegram inline mode.
- Streams media to keep memory usage modest. The bot stores history, settings, queues, and caches in `data/`.

## Requirements

- Python 3.8 or newer.
- A Telegram bot token from [@BotFather](https://t.me/BotFather).
- A Telegram destination: a private chat, group, or channel. For a channel, add the bot as an administrator with permission to post messages.
- Network access to Telegram and Danbooru. HoYoLAB and GitHub are only needed for those optional features.

The script is self-contained. It does not need `requirements.txt`.

## Quick start

1. Clone or download this repository.
2. Copy `.env.example` to `.env` and set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
3. Set a content source. For example, leave `BOT_PRESET=auto` and set `SERIES_TAGS=genshin_impact`, or provide `SEARCH_TAGS=scenery, sky, architecture`.
4. Start with a dry run to check configuration and media selection:

   ```shell
   python danbooru_tg_bot.py --dry-run
   ```

5. Send a real one-time batch:

   ```shell
   python danbooru_tg_bot.py --once
   ```

6. Run continuously:

   ```shell
   python danbooru_tg_bot.py --loop
   ```

The script loads `.env` from the same directory as the Python file. Existing process environment variables normally take precedence. The default timezone is `Asia/Kolkata`; it is used when `TZ` is unset or is plain `UTC`. `TZ` is the exception to the precedence rule: a `TZ` value in `.env` overrides an injected environment value because some hosting providers set `TZ=UTC` automatically.

## Telegram setup

1. Use BotFather to create a bot and copy its token.
2. For a private chat, open the bot and send it a message before using your numeric Telegram user ID as `TELEGRAM_CHAT_ID`.
3. For a channel, add the bot as an administrator and grant **Post messages**. Use the channel's `@username` or numeric `-100…` chat ID.
4. To enable the admin dashboard, set `ADMIN_USER_ID` to your numeric Telegram user ID. Admin commands and buttons are accepted only from those IDs in private chats.

Keep `.env` private. It contains the bot token and may contain a GitHub token. The included `.gitignore` excludes `.env` and runtime files.

## Content modes

`BOT_PRESET=auto` selects a mode from the settings you provide:

| Mode | What it does |
| --- | --- |
| `auto` | Uses tag search if `SEARCH_TAGS` is set; otherwise series discovery if `SERIES_TAGS` is set; otherwise a character roster if `CHARACTERS` or `CHARACTER_TAGS` is set; otherwise uses the built-in broad roster. |
| `series` | Uses `SERIES_TAGS` and discovers character tags from the series. |
| `characters` | Uses the character roster, which can be restricted with `CHARACTERS`. |
| `tags` | Searches `SEARCH_TAGS`, or falls back to series tags / a simple gender query when no search tags are set. |
| `all` | Broad character/tag behavior; with `auto`, the default falls back to the built-in character collection. |
| `genshin` | Enables the built-in Genshin roster and defaults Genshin birthday and HoYoLAB features on. |

`SERIES_TAGS` uses Danbooru copyright tags such as `honkai:_star_rail`. Separate multiple entries with commas, semicolons, or newlines. `SEARCH_TAGS` uses Danbooru search tags such as `landscape`, `sky`, or `architecture`.

`CHARACTERS` is a comma-separated roster restriction. `CHARACTER_TAGS` adds or overrides Danbooru tags using `display name=tag1|tag2; another name=tag`. Aliases merge with built-in aliases for known characters. Use Danbooru tag syntax with underscores and parenthetical series names where needed.

## Sending and selection behavior

- `SEND_AS=photo` sends Telegram photos; `SEND_AS=document` sends the original file as a document. Photo uploads are capped at Telegram's 10 MB photo limit even if `MAX_MB` is higher.
- `RATING` accepts `g`, `s`, `q`, `e`, comma-separated combinations, or `any`. The default is `g`.
- `REQUIRE_TAGS` requires every listed tag. Prefix a tag with `-` to exclude it. `EXCLUDE_TAGS` adds exclusions; use `none` to disable its defaults.
- `MIN_ASPECT` and `MAX_ASPECT` filter width divided by height.
- `MIN_SCORE` and `MIN_POSTS` set score and roster discovery thresholds.
- `SCORE_WEIGHT` controls how strongly high-scoring candidates are favored; `0` samples candidates evenly.
- `STRICT_CHARACTER=1` rejects posts tagged with additional characters.
- `FAVORITES` uses comma-separated names with optional weights, such as `furina=3, xiao=1`. Favorites are a boost, not a restriction.
- `GENDER=random` chooses one gender for an entire batch; `female`, `male`, or `any` control selection directly. Use `GENDER_OVERRIDES` to correct guesses.
- With more than one source in `SOURCES`, a character tag that Danbooru can't count or search (paywalled or restricted for your account) is validated, gendered and posted through the next source instead of being dropped. Danbooru is then skipped for that tag for six hours.
- To save traffic, a source that returns nothing usable for a tag three times in a row is skipped for that tag for three hours (in memory; a restart resets it). Gender mismatches don't count against a source.
- `MASCOT_TAGS` identifies non-human mascot characters such as `pochita`. Matching roster entries are classified as mascots and excluded from female/male gender balancing. In the admin DM, `/mascot add`, `/mascot del`, and `/mascot clear` manage live mascot overrides.

The bot tracks sent post IDs and MD5 hashes in `data/history.json`, preventing repeat posts while the history is retained. `MAX_HISTORY` controls its capacity.

## Scheduling

`--once` posts one batch and exits. External schedulers (cron, a hosting panel, or GitHub Actions) decide how often it runs. `--loop` runs continuously at `INTERVAL_MINUTES` intervals. `RUN_MODE=loop` makes a no-argument launch behave like `--loop`.

For explicit local-time posting slots, set `SCHEDULE_SLOTS`, for example:

```dotenv
SCHEDULE_SLOTS=08:00=genshin:5,13:00=characters:3,21:30=landscapes:2
```

Each entry is `HH:MM=profile:count`. Profile and count are optional; the profile defaults to `genshin` and count falls back to the configured batch count. `MISSED_SLOT_POLICY` controls how overdue slots are handled: `skip`, `latest`, or `catchup`.

Set `QUIET_HOURS=23:30-07:00` to pause scheduled publishing overnight; ranges can cross midnight. Set `DAILY_POST_LIMIT` to cap normal published posts per local day (`0` means unlimited). `TZ` controls local scheduling and log time when the platform supports the requested timezone, for example `Asia/Kolkata`.

## Optional features

### Admin dashboard and manual approval

Set `ADMIN_USER_ID` to enable private admin commands and dashboard buttons. `APPROVAL_MODE=manual` sends candidate previews to the admin for approval before publication. Admin ID values may be separated with commas or whitespace.

Useful commands include `/start`, `/status`, `/help`, `/stats`, `/logs`, `/post`, `/wallpaper`, `/variant`, `/sources`, `/credentials`, `/env`, `/health`, `/official`, `/index`, `/pause`, `/resume`, `/queue`, `/retry`, `/config`, `/profiles`, `/setprofile`, `/set`, `/fav`, `/char`, `/ban`, `/backup`, `/restore`, and `/update`. The exact command list is also shown by `/help` in Telegram. Destructive operations use confirmation buttons.

`/credentials` manages source API settings in the admin DM. Use `/credentials set gelbooru_user_id 12345` or `/credentials set gelbooru_api_key YOUR_KEY`; `/credentials` lists configured values in masked form, and `/credentials clear <key>` removes a saved override. Supported settings include Danbooru login/key/URL, Gelbooru user ID/key/URL, Konachan login/API key/password hash/URL, and Wallhaven API key/URL. Values are stored locally in `DATA_DIR/admin_credentials.json` and excluded from Gist and ZIP backups. Clearing an override restores the corresponding environment setting.

For Konachan API authentication, set `KONACHAN_LOGIN` and `KONACHAN_API_KEY` using the API key shown in your Konachan account. Both values must be set; the bot prefers this key when present. For older Moebooru API setups, `KONACHAN_PASSWORD_HASH` is supported as a fallback with the login; use Konachan's site-specific salted SHA-1 hash, never your plaintext password. If neither credential is configured, requests remain anonymous. In the admin DM, use `/credentials set konachan_login USERNAME` and `/credentials set konachan_api_key KEY`. The legacy hash can be set with `/credentials set konachan_password_hash HASH`. Keys and hashes are masked in credential listings.

### Admin DM control panel

The dashboard (`/start`) has buttons for gender, pause/resume, posting, wallpapers, variants, sources, environment, health, config, favorites, logs, backup, update and character rebuild. Coloured buttons mark the active choice (blue), enabled toggles and confirmations (green) and destructive or pause actions (red).

- `/env` shows the effective value of every setting on the host, grouped (core, schedule, filters, gender, wallpaper and variants, events, source keys, infra and updates). Secrets are masked. A green dot means the setting can be changed live with `/set <NAME> <value>`; a circular-arrows mark means it only changes in the host environment or `.env` (restart needed). A lightning mark shows a live override value. `/env <text>` searches by name.
- `/health` (or the Health button) pings Telegram and every image source once and reports post counts and response times, with hints for missing Gelbooru credentials. It downloads only small JSON listings.
- `/credentials` (also reachable from `/sources` and `/env`) shows which API settings are configured. The message you send with a key is deleted from the chat automatically after it is saved.

### Source fallback chain

When a source has nothing usable for a search, the bot tries the next one in the chain **Danbooru > Gelbooru > Pixiv > Konachan > Yande.re**. The sources you picked (`SOURCES`, or the one in `/post from pixiv` or `/variant from gelbooru`) are tried first, then the rest of the chain. Pixiv joins the chain only when a refresh token is set, and Wallhaven is never added automatically. This covers scheduled posts, `/post`, `/variant` and birthday drops. Turn it off with `SOURCE_FALLBACK=0` or `/set source_fallback off` to use only the sources you listed.

### Pixiv

Add `pixiv` to `SOURCES` and set `PIXIV_REFRESH_TOKEN`. Pixiv has no public API, so the bot uses the same mobile-app interface as the `pixivpy` library; this is unofficial and Pixiv can change or block it. Get a refresh token once with a helper such as `gppt` (`get-pixivpy-token`) or the PKCE login script in the `pixivpy` README, then run `/credentials set pixiv_refresh_token YOUR_TOKEN` in the admin DM (your message is deleted) or put it in `.env`. Pixiv may rotate the token; the bot saves the new one in `DATA_DIR/admin_credentials.json`.

- **Searching:** character tags such as `furina_(genshin_impact)` are turned into Japanese Pixiv tags with a built-in map (most of the Genshin roster, plus common series such as 原神 and 崩壊:スターレイル). Unmapped names are searched in English with Pixiv's translated-tag matching. Add or override names with `PIXIV_TAG_MAP="furina=フリーナ;hu tao=胡桃"`.
- **Quality filters:** `PIXIV_MIN_BOOKMARKS` (default 200) replaces the booru score for Pixiv. AI-generated works are skipped unless `PIXIV_ALLOW_AI=1`. Manga and ugoira are skipped. X-restricted works count as rating `e`, and the safe/mild/suggestive levels map to `g`/`s`/`q`.
- **Limits:** Pixiv posts have no reliable booru tags, so `REQUIRE_TAGS` (such as `solo`), the series check and the character-count check are not enforced on them. Pixiv is not used for tag/character discovery.
- **Multi-page works:** a work with several pages is posted as one album of its pages (page order, up to `PIXIV_ALBUM_MAX`, default 4), because artists on Pixiv post an image and its variants together. Set `PIXIV_ALBUMS=0` to post only the first page. `/variant from pixiv` (or `/variant furina from pixiv`) picks a multi-page work and posts its pages as the variant album, up to `VARIANT_MAX`. Single-page works have no variants.
- **How a booru character becomes a Pixiv search:** the character roster stays Danbooru tags. For Pixiv each tag is turned into a Japanese search word: first your `PIXIV_TAG_MAP`, then the built-in name map (Genshin cast and common series), then the **Japanese alias on Danbooru's tag wiki**, which the bot looks up once per character and caches in `data/pixiv_names.json`. If none exists it searches the English name plus the series name.
- **Filters on Pixiv posts:** Pixiv has no booru tags, so the bot builds tags from the work's own tags. Rating, `min_score` (bookmarks), `PIXIV_MIN_BOOKMARKS`, excluded artists, `EXCLUDE_TAGS` (`comic`, `4koma`, `ai-generated`, `monochrome` and `chibi` also match Pixiv's Japanese tags) and the gender batch rules apply. `STRICT_CHAR` rejects works tagged with another known character. `REQUIRE_TAGS` (like `solo`) and series checks cannot be enforced on Pixiv.
- **Live settings:** change them from the admin DM without a restart: `/set pixiv_min_bookmarks 50`, `/set pixiv_allow_ai on`, `/set pixiv_albums off`, `/set pixiv_album_max 6`, `/set pixiv_tag_map furina=フリーナ; hu tao=胡桃` (`/set pixiv_tag_map none` clears it). They are listed under `/config` > Focus.
- **Bandwidth:** images are fetched from `i.pximg.net` with the Pixiv referer. The bot prefers the resized ~1200px version for photos.

### Tag groups in the focus mix

`/focus add` mixes series, characters and tag groups by weight. A `tags` entry with several tags is one group, and a post must have **all** of them:

```text
/focus add tags #tan #swimsuit 2, tags #beach #bikini, series dandadan 1
```

Commas separate groups, a trailing number is the weight, `#` is optional, and `-tag` excludes a tag. Run as many groups side by side as you like; each batch picks one by weight. Danbooru searches only two tags at once, so for groups of three or more the first two are searched and the rest are checked locally (put the rarest tags first). `/focus del #tan #swimsuit` and `/focus weight #tan #swimsuit 5` work on the whole group, and `/focus` lists it. Adding a group that has no posts on Danbooru shows a warning.

### Smart layer: quality, learning and timing

Three switches (all in `/config` → Filters, or `/set smart_quality|smart_learning|smart_timing on|off`; `/smart` shows what the bot has learned):

- **`smart_quality`** (default on): rejects posts tagged `watermark`, `web_address`, `jpeg_artifacts` or `lowres`, and lowers the pick weight of comics, sketches, monochrome and text-heavy images, controversial posts (many downvotes) and boosts well-favourited, `absurdres` and official art. It works from tags and Danbooru's score data only; the bot does not decode images.
- **`smart_learning`** (default on): every post is stored with its artist, characters, series, tags and hour. When the bot is an **admin of the channel** and `ADMIN_USER_ID` is set, Telegram sends it reaction counts (`message_reaction_count`; bots cannot read view counts). Once 12 posts older than 2 hours have reactions, artists, characters, series and tags whose posts beat the channel average are picked more often (and the weaker ones less, between ×0.5 and ×2, shrunk toward average for small samples). Focus-mix series and characters are weighted the same way. Data is kept in `data/smart.json` (last 400 posts, included in the backup); `/smart reset` forgets it.
- **`smart_timing`** (default off): when learning is active and the current hour has performed clearly worse than your average (×0.6 or less), a scheduled interval batch is skipped, never more than two in a row. Fixed `schedule_slots` are never skipped; `/smart` lists your best and weakest hours so you can place slots yourself.

- **Approve/reject learning** (part of `smart_learning`, needs `APPROVAL_MODE`): every Approve counts as a strong positive and every Reject as a strong negative for that post's artist, characters, series and tags. It activates after 8 choices and works on channels too small for reactions to teach anything. The last 600 choices are kept in `data/smart.json`.

Reactions only reflect what your audience actually clicks, so small channels learn slowly. Nothing changes until there is enough data.

### Join requests

For channels with "Approve new members" on. Add the bot as a channel admin with the **Invite users** right, then `/joins on` (or `AUTO_APPROVE_JOINS=1`). New join requests are approved automatically and bot accounts are declined. `/joins` shows counters since start.

The Bot API only delivers *new* requests; it cannot list or count the pending backlog. To clear an existing backlog, use the forwarder's user session (`/fwd joins` in the queue poster, see tg-channel-forwarder).

### Paired variant albums

`VARIANT_PER_DAY=1` posts that many albums per day, each made of an image and its Danbooru/Gelbooru/Yande.re/Konachan parent/child variants (2 to `VARIANT_MAX` images, sorted by rating then post ID). `VARIANT_HOUR` sets the first drop time, `VARIANT_SEND` is `auto` (follow `SEND_AS`), `photo` or `document`, and `VARIANT_SOURCES` optionally limits the sources (blank follows `SOURCES`; Wallhaven has no variants). Albums follow the active focus, rating and gender. Siblings must pass the same rating and tag filters, but not the minimum score. Siblings tagged `duplicate`, `resized`, `cropped` and the like, siblings with a different canvas shape (crops), and siblings with the same rating and nearly identical tags are skipped, so albums never pair look-alike or chopped copies. Byte-identical files are dropped too. Posts tagged `cropped`, `duplicate` or `resized` are also never picked for regular posts. Use `/variant [character or tag]`, the Variant button, or `python danbooru_tg_bot.py --variant` for one now. Set `VARIANT_PER_DAY=0` to turn it off.

### Wallpapers and birthdays

`WALLPAPER_PER_DAY=0` disables scheduled wallpaper drops. `WALLPAPER_HOUR` accepts `9`, `09:30`, `6:30 am`, or `18:45`; multiple daily drops are spaced through the day. `WALLPAPER_TYPE` chooses `pc` or `mobile`. `WALLPAPER_SEND=both` sends a preview and then the original file; `document` sends only the original. `WALLPAPER_MAX_MB` and `WALLPAPER_MIN_PX` filter candidates.

### Image sources

`SOURCES` accepts a comma-separated mix of `danbooru`, `yandere`, `konachan`, `gelbooru`, `wallhaven`, and `pixiv`. Danbooru is the default; the bot randomly chooses among enabled sources for each search. `WALLPAPER_SOURCES` optionally selects a separate source mix for scheduled wallpaper drops; blank follows `SOURCES`.

Yande.re and Konachan use their Moebooru-compatible APIs. Konachan accepts `KONACHAN_LOGIN` and `KONACHAN_API_KEY` for authenticated requests, with `KONACHAN_PASSWORD_HASH` retained as a legacy fallback. Gelbooru accepts `GELBOORU_USER_ID` and `GELBOORU_API_KEY` for authenticated requests. Wallhaven uses `WALLHAVEN_API_KEY` for API access and NSFW results. Per-source URLs can be set with `DANBOORU_URL`, `YANDERE_URL`, `KONACHAN_URL`, `GELBOORU_URL`, and `WALLHAVEN_URL`.

In the admin DM, `/sources` opens source controls. Use `/sources use danbooru,gelbooru` for ordinary posting sources and `/sources wp wallhaven,konachan` for wallpaper sources. A one-off command can select a source, for example `/post from gelbooru furina 3` or `/wallpaper pc from wallhaven`. Multi-tag spotlight queries use commas or plus signs as AND separators, with an optional count at the end: `/post from gelbooru tag_one, tag_two, tag_three 5`. Booru sources search with the first two tags and locally check any additional tags against each result’s tag list. Wallhaven uses its API’s `+tag` AND query syntax.

`/tag <query>` searches the active sources; `/tag gelbooru <query>` selects one source, and `/tag all <query>` searches every supported source. Category filters remain available, for example `/tag danbooru char firefly` or `/tag gelbooru series star rail`. Results show the source, category (when available), and post count (when provided by that API). Wallhaven has no tag-list API, so its lookup samples tags from a few matching wallpapers.

`BIRTHDAYS=1` enables birthday spotlights for the configured roster. Defaults vary: birthdays default on for the Genshin preset or when `CUSTOM_BIRTHDAYS` is set, otherwise off. `CUSTOM_BIRTHDAYS` uses `name=MM-DD; another=MM-DD`. `BIRTHDAY_MESSAGE` supports `{name}` and `{date}`. `BIRTHDAY_IMAGES` controls spotlight size.

Birthday and character spotlight posts use the active profile’s rating, score, size, artist, and tag filters. Multi-tag `/post` searches keep the tag terms joined with separate hashtags in the caption.

### Reverse image search

Set `SAUCE_LOOKUP_ENABLED=1` to add `/sauce`, `/sfw`, `/nsfw`, `/art`, and `/anime` commands to the same bot and long-polling process. In a private chat, sending an image starts a general source search automatically. In groups, reply to an image with one of the search commands. Results can include SauceNAO source links or trace.moe anime episode/timestamp links. `/sfw` reduces adult database results but cannot guarantee that every result is safe; NSFW titles and tags are spoiler-wrapped by default.

Set `SAUCENAO_API_KEY` for shared SauceNAO searches. Users can instead privately set their own key with `/setkey` and remove it with `/delkey`; personal keys are stored only in the local SQLite cache database and are excluded from backups. `/setmask dbmask <integer>` and `/setmask dbmaski <integer>` customize SauceNAO database inclusion/exclusion. `/spoiler` toggles spoiler formatting per chat, and `/quota` shows cache and quota information. `TRACE_MOE_API_KEY` is optional. `/anime` uses trace.moe directly; general `/sauce` and `/sfw` searches can fall back to trace.moe when SauceNAO has no strong match.

Inline queries such as `@your_bot art https://example.com/image.jpg` require enabling inline mode for the bot with BotFather. Inline image URLs are limited to public HTTP(S) hosts and are fetched with SSRF checks. User-provided images are uploaded to SauceNAO or trace.moe for matching; enable this feature only if that data flow is acceptable. Reverse search is available in `--loop` mode, which runs the bot's single Telegram poller. Avoid running multiple instances with the same bot token.

### HoYoLAB official content

For the Genshin preset, `HOYOLAB_OFFICIAL` defaults on; for other presets it defaults off. Set it to `1` to enable checks. Individual switches control birthdays, monthly calendars, special art, and official wallpaper series. `HOYOLAB_UID` selects the official account and `HOYOLAB_INTERVAL_MINUTES` controls polling in loop mode.

### Channel index

`INDEX_POSTS=1` maintains Female, Male, and Other hashtag index posts. Set `INDEX_MESSAGE_IDS` to the existing Telegram message IDs to edit after a redeploy. `INDEX_PIN=1` pins the first index post when it creates one. The bot needs the appropriate channel permissions.

### Backup and restore

The bot can create a ZIP backup from `/backup`, send it to the admin, and optionally sync a snapshot to a private GitHub Gist. Configure `BACKUP_GIST_ID`, `GITHUB_TOKEN` (with Gist access), and optionally `BACKUP_GIST_FILE`. `BACKUP_INTERVAL_HOURS=0` disables scheduled Gist backups. A fresh host can automatically restore from the configured Gist when its history file is missing.

You can also send/reply to a ZIP backup with `/restore`, or use `/restore gist`. ZIP restore accepts only the bot's recognized JSON data files and enforces decompression limits. Restoring replaces local state and restarts the bot.

### Self-update

Self-update is off by default (`SELF_UPDATE=0`). It replaces this script with a downloaded version only when `SELF_UPDATE` is enabled or an admin requests `/update`. `SELF_UPDATE_SHA256` is optional: when set, it must be the trusted, exact 64-character SHA-256 digest of the script and a mismatch prevents replacement; when blank, the bot still requires an HTTPS URL and a script that passes its content and syntax checks, but skips digest verification. `SELF_UPDATE_URL` defaults to `https://raw.githubusercontent.com/infinity6901/tg-image-bot/main/danbooru_tg_bot.py`.

## Command-line options

```text
python danbooru_tg_bot.py --check
python danbooru_tg_bot.py --dry-run
python danbooru_tg_bot.py --once
python danbooru_tg_bot.py --loop
python danbooru_tg_bot.py --wallpaper pc
python danbooru_tg_bot.py --wallpaper mobile
python danbooru_tg_bot.py --birthday "Furina"
python danbooru_tg_bot.py --post-index
python danbooru_tg_bot.py --check-official
```

`--check` verifies Telegram and Danbooru access. `--dry-run` picks and downloads candidates without sending or recording them. `--wallpaper`, `--variant`, `--birthday`, `--post-index`, and `--check-official` run their named task and exit. These options are mutually exclusive.

## Configuration reference

Every environment variable read by the script is listed and commented in [`.env.example`](.env.example). Copy it to `.env` and edit the values. Empty values normally use the documented defaults.

Commonly changed variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | — | Required BotFather token. |
| `TELEGRAM_CHAT_ID` | — | Required destination chat, group, or channel. |
| `BOT_PRESET` | `auto` | Selects content discovery behavior. |
| `SERIES_TAGS` / `SEARCH_TAGS` | empty | Choose series discovery or direct tag search. |
| `IMAGES_PER_RUN` | `5` | Images per ordinary batch (1–10). |
| `INTERVAL_MINUTES` | `60` | Delay between `--loop` batches. |
| `DATA_DIR` | Script directory + `data/` | Persistent runtime data directory. |
| `ADMIN_USER_ID` | empty | Enables the private admin dashboard for these user IDs. |
| `APPROVAL_MODE` | `auto` | Use `manual` to require admin approval. |
| `SCHEDULE_SLOTS` | empty | Optional daily profile/count schedule. |
| `QUIET_HOURS` | empty | Optional local-time posting pause. |
| `DAILY_POST_LIMIT` | `0` | Local-day publish cap; zero is unlimited. |

## Runtime data and deployment

Keep `DATA_DIR` on a persistent disk/volume for hosted deployments. It stores history, the character cache, state overrides, profiles, queues, analytics, approvals, and schedule progress. If this directory is ephemeral, redeploys can lose state and allow previously sent posts to be selected again. The optional Gist backup can restore much of this state.

`PORT` optionally starts a small HTTP health endpoint on `0.0.0.0` for hosts that require a listening port. The endpoint reports process health; it is not an authenticated administration API.

For a simple container or host start command, use:

```shell
python danbooru_tg_bot.py --loop
```

If the host does not allow custom arguments, set `RUN_MODE=loop` and launch the script without arguments. For a scheduled job, use `python danbooru_tg_bot.py --once`.

## Troubleshooting

- **Missing token or chat ID:** set both required Telegram variables and confirm the bot can access the destination.
- **403 from Telegram:** confirm the bot is a channel admin and has posting permission, or start a private chat with the bot first.
- **No candidates:** loosen `MIN_SCORE`, `MIN_POSTS`, aspect bounds, required tags, or exclusions; check Danbooru availability with `--check`.
- **Admin commands do nothing:** configure the correct numeric `ADMIN_USER_ID`, run with `--loop`, and DM the bot in a private chat.
- **Reverse search returns no match:** set `SAUCE_LOOKUP_ENABLED=1`, provide a `SAUCENAO_API_KEY` or set a personal key with `/setkey`, and confirm inline mode in BotFather if using inline queries.
- **Schedule times are wrong:** check `TZ` and confirm the host has timezone data. `WALLPAPER_HOUR` and `BIRTHDAY_HOUR` accept local clock formats.
- **Gist restore fails:** confirm Gist ID, filename, token permissions, and that the Gist contains a backup created by this bot.
- **Self-update is skipped:** check logs for URL, download, content, or configured digest validation errors.

## Security notes

- Never commit `.env`, Telegram bot tokens, or GitHub tokens. `.env.example` contains placeholders only.
- Only give `ADMIN_USER_ID` access to trusted people. Admins can publish, modify live configuration, and restore saved state.
- Self-update is code execution by design. A configured SHA-256 pin verifies the exact script; leaving it blank skips that integrity check.
- A Gist backup may contain bot history, configuration overrides, chat identifiers, and queue records. Keep the Gist private and protect its token.
- Telegram and source API credentials, including Konachan login and key/hash, are sent only to their configured endpoints; do not point API URL overrides at untrusted hosts.
- Admin-managed source credentials are stored in `DATA_DIR/admin_credentials.json`, which is not included in backups. The bot deletes your `/credentials set ...` message after saving it; if Telegram refuses the delete, remove the message yourself.

## Repository contents

- `danbooru_tg_bot.py` — the main bot, scheduler, admin dashboard, and publisher.
- `sauce_lookup.py` — the optional SauceNAO/trace.moe search engine and cache.
- `tests/test_sauce_lookup.py` — unit tests for the reverse-search module (`python3 -m unittest discover -s tests`).
- `.env.example` — full configuration template with defaults and explanations.
- `.gitignore` — excludes secrets, runtime state, and temporary files.

