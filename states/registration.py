from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    name = State()
    genre = State()
    artists = State()
