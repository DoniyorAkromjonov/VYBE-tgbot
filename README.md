# VYBE Telegram Bot

VYBE helps people discover new friends through shared music taste. It is an aiogram 3.x MVP with JSON storage designed behind reusable repository helpers for an easy later move to SQLite or PostgreSQL.

## Requirements

- Python 3.12+
- A Telegram bot token from BotFather

## Run locally

1. Create and activate a virtual environment.
2. Install packages: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set `BOT_TOKEN`.
4. Run: `python main.py`

## Features

- English, Russian, and Uzbek UI.
- FSM registration: name, genre, and multiple favorite artists.
- Profile and in-place profile editing.
- Durable `users.json` user storage keyed by unique `telegram_id`.
- Friend matching: 60 points for the same genre and 10 per common artist, capped at 100 and sorted descending.
- Twenty genres and approximately thirty artists per genre from JSON catalogs.

## Layout

```text
main.py                 application entry point and handlers
utils/json_storage.py   reusable JSON repository and matching functions
utils/localization.py   locale loading
keyboards/              inline keyboard factories
states/                 aiogram FSM states
data/                   genres and artists catalogs
locales/                en, ru, uz interface text
users.json              persistent application user data
```

`utils/json_storage.py` exposes `load_users`, `save_users`, `get_user`, `update_user`, `delete_user`, `get_common_artists`, `calculate_match_score`, and `find_matching_users`. Future signals such as Spotify artists, listening time, mood, or country can be added to `calculate_match_score` while keeping handlers unchanged.
