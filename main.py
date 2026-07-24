from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config import get_settings
from keyboards.factories import (artist_keyboard, genres_keyboard, language_keyboard,
                                 menu_keyboard, settings_keyboard)
from states.registration import Registration
from utils.json_storage import find_matching_users, get_user, update_user
from utils.localization import text

router = Router()
DATA_DIR = Path(__file__).resolve().parent / "data"
GENRES = json.loads((DATA_DIR / "genres.json").read_text(encoding="utf-8"))
ARTISTS = json.loads((DATA_DIR / "artists.json").read_text(encoding="utf-8"))


def lang(user_id: int) -> str:
    return (get_user(user_id) or {}).get("language", "en")


def is_registered(user: dict | None) -> bool:
    return bool(user and user.get("chosen_name") and user.get("genre"))


async def show_home(message: Message, user_id: int) -> None:
    user = get_user(user_id)
    language = lang(user_id)
    if is_registered(user):
        await message.answer(text(language, "welcome_back", name=user["chosen_name"]),
                             reply_markup=menu_keyboard(language, True))
    else:
        await message.answer(text(language, "welcome"),
                             reply_markup=menu_keyboard(language, False))


@router.message(CommandStart())
async def start(message: Message) -> None:
    telegram_user = message.from_user
    if not telegram_user:
        return
    old_user = get_user(telegram_user.id)
    update_user(telegram_user.id, username=telegram_user.username,
                telegram_first_name=telegram_user.first_name)
    if old_user is None:
        await message.answer(text("en", "choose_language"), reply_markup=language_keyboard())
        return
    await show_home(message, telegram_user.id)


@router.callback_query(F.data.startswith("lang:"))
async def select_language(query: CallbackQuery) -> None:
    language = query.data.split(":", 1)[1]
    update_user(query.from_user.id, language=language, username=query.from_user.username,
                telegram_first_name=query.from_user.first_name)
    await query.answer()
    await query.message.answer(text(language, "language_saved"))
    await show_home(query.message, query.from_user.id)


@router.callback_query(F.data == "register")
async def register(query: CallbackQuery, state: FSMContext) -> None:
    language = lang(query.from_user.id)
    await state.set_state(Registration.name)
    await query.answer()
    await query.message.answer(text(language, "ask_name"))


@router.message(Registration.name)
async def save_name(message: Message, state: FSMContext) -> None:
    language = lang(message.from_user.id)
    if not message.text or not message.text.strip():
        await message.answer(text(language, "invalid_name"))
        return
    update_user(message.from_user.id, chosen_name=message.text.strip())
    data = await state.get_data()
    if data.get("editing_name"):
        await state.clear()
        await message.answer(text(language, "saved"))
        await show_home(message, message.from_user.id)
        return
    await state.set_state(Registration.genre)
    await message.answer(text(language, "ask_genre"), reply_markup=genres_keyboard(language, GENRES))


@router.callback_query(Registration.genre, F.data.startswith("genre:"))
async def save_genre(query: CallbackQuery, state: FSMContext) -> None:
    genre = query.data.split(":", 1)[1]
    if genre not in ARTISTS:
        await query.answer()
        return
    update_user(query.from_user.id, genre=genre, artists=[])
    await state.update_data(selected_artists=[])
    await state.set_state(Registration.artists)
    language = lang(query.from_user.id)
    await query.answer()
    await query.message.answer(text(language, "ask_artists"),
                               reply_markup=artist_keyboard(language, ARTISTS[genre], []))


@router.callback_query(Registration.artists, F.data.startswith("artist:"))
async def toggle_artist(query: CallbackQuery, state: FSMContext) -> None:
    artist = query.data.split(":", 1)[1]
    data = await state.get_data()
    selected = data.get("selected_artists", [])
    selected = [value for value in selected if value != artist] if artist in selected else selected + [artist]
    await state.update_data(selected_artists=selected)
    user = get_user(query.from_user.id) or {}
    language = lang(query.from_user.id)
    await query.answer()
    await query.message.edit_reply_markup(reply_markup=artist_keyboard(language, ARTISTS[user["genre"]], selected))


@router.callback_query(Registration.artists, F.data.in_({"artists_done", "artists_skip"}))
async def complete_artists(query: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    selected = [] if query.data == "artists_skip" else data.get("selected_artists", [])
    user = get_user(query.from_user.id) or {}
    update_user(query.from_user.id, artists=selected,
                registration_date=user.get("registration_date") or datetime.now().strftime("%Y-%m-%d %H:%M"))
    language = lang(query.from_user.id)
    await state.clear()
    await query.answer()
    await query.message.answer(text(language, "registration_done"))
    await show_home(query.message, query.from_user.id)


@router.callback_query(F.data == "profile")
async def profile(query: CallbackQuery) -> None:
    user = get_user(query.from_user.id) or {}
    language = lang(query.from_user.id)
    artists = "\n".join(f"• {artist}" for artist in user.get("artists", [])) or text(language, "unknown")
    username = f"@{user['username']}" if user.get("username") else text(language, "unknown")
    await query.answer()
    await query.message.answer(text(language, "profile", name=user.get("chosen_name") or text(language, "unknown"),
                                    username=username, genre=user.get("genre") or text(language, "unknown"),
                                    artists=artists, language=user.get("language", "en"),
                                    date=user.get("registration_date") or text(language, "unknown")))


@router.callback_query(F.data == "friends")
async def friends(query: CallbackQuery) -> None:
    language = lang(query.from_user.id)
    matches = find_matching_users(query.from_user.id)
    await query.answer()
    if not matches:
        await query.message.answer(text(language, "no_matches"))
        return
    lines = [text(language, "matches_header")]
    for match in matches:
        common = "\n".join(f"• {artist}" for artist in match["common_artists"]) or text(language, "common_none")
        username = f"@{match['username']}" if match.get("username") else text(language, "unknown")
        lines.append(text(language, "match", name=match.get("chosen_name") or text(language, "unknown"),
                          username=username, score=match["compatibility"], genre=match.get("genre", ""), artists=common))
    await query.message.answer("\n\n────────────\n\n".join(lines))


@router.callback_query(F.data == "settings")
async def settings(query: CallbackQuery) -> None:
    language = lang(query.from_user.id)
    await query.answer()
    await query.message.answer(text(language, "settings"), reply_markup=settings_keyboard(language))


@router.callback_query(F.data == "change_language")
async def change_language(query: CallbackQuery) -> None:
    await query.answer()
    await query.message.answer(text(lang(query.from_user.id), "choose_language"), reply_markup=language_keyboard())


@router.callback_query(F.data == "edit_name")
async def edit_name(query: CallbackQuery, state: FSMContext) -> None:
    language = lang(query.from_user.id)
    await state.update_data(editing_name=True)
    await state.set_state(Registration.name)
    await query.answer()
    await query.message.answer(text(language, "edit_name"))


@router.callback_query(F.data == "edit_genre")
async def edit_genre(query: CallbackQuery, state: FSMContext) -> None:
    language = lang(query.from_user.id)
    await state.set_state(Registration.genre)
    await query.answer()
    await query.message.answer(text(language, "ask_genre"), reply_markup=genres_keyboard(language, GENRES))


@router.callback_query(F.data == "edit_artists")
async def edit_artists(query: CallbackQuery, state: FSMContext) -> None:
    user = get_user(query.from_user.id) or {}
    language = lang(query.from_user.id)
    if not user.get("genre"):
        await query.answer()
        return
    selected = user.get("artists", [])
    await state.update_data(selected_artists=selected)
    await state.set_state(Registration.artists)
    await query.answer()
    await query.message.answer(text(language, "ask_artists"), reply_markup=artist_keyboard(language, ARTISTS[user["genre"]], selected))


@router.callback_query(F.data == "back")
async def back(query: CallbackQuery) -> None:
    await query.answer()
    await show_home(query.message, query.from_user.id)


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    bot = Bot(get_settings().bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
