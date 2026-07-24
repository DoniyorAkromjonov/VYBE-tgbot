"""JSON repository for VYBE users.

The public functions deliberately use dictionaries so the repository can later be
replaced by a database repository without changing handlers.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
USERS_FILE = ROOT_DIR / "users.json"


def load_users() -> list[dict[str, Any]]:
    """Return all users and create an empty storage file on first use."""
    if not USERS_FILE.exists():
        USERS_FILE.write_text("[]\n", encoding="utf-8")
        return []
    try:
        data = json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RuntimeError("users.json contains invalid JSON") from error
    if not isinstance(data, list):
        raise RuntimeError("users.json must contain a JSON list")
    return [item for item in data if isinstance(item, dict)]


def save_users(users: list[dict[str, Any]]) -> None:
    """Safely persist the full collection without losing concurrent file contents."""
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", delete=False,
                            dir=USERS_FILE.parent, suffix=".tmp") as stream:
        json.dump(users, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        temp_path = Path(stream.name)
    os.replace(temp_path, USERS_FILE)


def get_user(telegram_id: int) -> dict[str, Any] | None:
    return next((user for user in load_users()
                 if user.get("telegram_id") == telegram_id), None)


def update_user(telegram_id: int, **changes: Any) -> dict[str, Any]:
    """Create or update one unique Telegram user, retaining unspecified fields."""
    users = load_users()
    user = next((item for item in users if item.get("telegram_id") == telegram_id), None)
    if user is None:
        user = {
            "telegram_id": telegram_id,
            "username": None,
            "telegram_first_name": None,
            "chosen_name": None,
            "language": "en",
            "genre": None,
            "artists": [],
            "registration_date": None,
        }
        users.append(user)
    user.update(changes)
    user["telegram_id"] = telegram_id
    # Repair historical duplicates while keeping the most recently updated record.
    unique_users = [item for item in users if item is user or item.get("telegram_id") != telegram_id]
    save_users(unique_users)
    return user.copy()


def delete_user(telegram_id: int) -> bool:
    users = load_users()
    remaining = [user for user in users if user.get("telegram_id") != telegram_id]
    if len(remaining) == len(users):
        return False
    save_users(remaining)
    return True


def get_common_artists(first: dict[str, Any], second: dict[str, Any]) -> list[str]:
    second_artists = {str(name).casefold(): str(name) for name in second.get("artists", [])}
    return [str(name) for name in first.get("artists", [])
            if str(name).casefold() in second_artists]


def calculate_match_score(first: dict[str, Any], second: dict[str, Any]) -> int:
    """Return a capped score; new signals can be added here without handler changes."""
    score = 60 if first.get("genre") and first.get("genre") == second.get("genre") else 0
    score += 10 * len(get_common_artists(first, second))
    return min(score, 100)


def find_matching_users(telegram_id: int) -> list[dict[str, Any]]:
    current = get_user(telegram_id)
    if not current:
        return []
    matches: list[dict[str, Any]] = []
    for candidate in load_users():
        if candidate.get("telegram_id") == telegram_id:
            continue
        common_artists = get_common_artists(current, candidate)
        score = calculate_match_score(current, candidate)
        if score:
            matches.append({**candidate, "compatibility": score,
                            "common_artists": common_artists})
    return sorted(matches, key=lambda item: item["compatibility"], reverse=True)
