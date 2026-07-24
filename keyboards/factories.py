from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from utils.localization import text


def language_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for code, label in (("en", "🇺🇸 English"), ("ru", "🇷🇺 Русский"), ("uz", "🇺🇿 O'zbekcha")):
        builder.button(text=label, callback_data=f"lang:{code}")
    builder.adjust(1)
    return builder.as_markup()


def menu_keyboard(language: str, registered: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if registered:
        for action in ("friends", "profile", "settings"):
            builder.button(text=text(language, f"button_{action}"), callback_data=action)
    else:
        builder.button(text=text(language, "button_register"), callback_data="register")
    builder.adjust(1)
    return builder.as_markup()


def genres_keyboard(language: str, genres: list[str], prefix: str = "genre") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for genre in genres:
        builder.button(text=genre, callback_data=f"{prefix}:{genre}")
    builder.adjust(2)
    return builder.as_markup()


def artist_keyboard(language: str, artists: list[str], selected: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for artist in artists:
        mark = "✅ " if artist in selected else ""
        builder.button(text=f"{mark}{artist}", callback_data=f"artist:{artist}")
    builder.button(text=text(language, "button_done"), callback_data="artists_done")
    builder.button(text=text(language, "button_skip"), callback_data="artists_skip")
    builder.adjust(2)
    return builder.as_markup()


def settings_keyboard(language: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for action in ("change_language", "edit_genre", "edit_artists", "edit_name"):
        builder.button(text=text(language, f"button_{action}"), callback_data=action)
    builder.button(text=text(language, "button_back"), callback_data="back")
    builder.adjust(1)
    return builder.as_markup()
