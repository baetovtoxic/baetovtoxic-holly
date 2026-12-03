import asyncio
import datetime as dt
import re

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp,
                           Message, WebAppInfo)

from . import config, db, practices

router = Router()
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

WELCOME = ("Holly — 60 секунд, которые возвращают тебе управление собой.\n\n"
           "Каждый день — одна короткая практика. Оцениваешь стресс до и после, "
           "через 30 дней видно, что реально работает.\n\n"
           "/today — практика дня\n/time 08:30 — время напоминания\n"
           "/off и /on — выключить и включить напоминания\n/join КОД — вступить в команду")


def kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Открыть Holly", web_app=WebAppInfo(url=config.WEBAPP_URL))]])


@router.message(Command("start"))
async def start(m: Message):
    await db.upsert_user(m.from_user.id, m.from_user.first_name or "")
    await m.answer(WELCOME, reply_markup=kb())


@router.message(Command("today"))
async def today(m: Message):
    u = await db.upsert_user(m.from_user.id, m.from_user.first_name or "")
    p = practices.plan_for(m.from_user.id, dt.date.fromisoformat(u["start_day"]),
                           db.now_local().date())
    await m.answer(f"День {p['day_n']}. Открой практику дня:", reply_markup=kb())


@router.message(Command("time"))
async def set_time(m: Message, command: CommandObject):
    await db.upsert_user(m.from_user.id, m.from_user.first_name or "")
    arg = (command.args or "").strip()
    if not TIME_RE.match(arg):
        return await m.answer("Формат: /time 08:30")
    await db.set_settings(m.from_user.id, remind_time=arg)
    await m.answer(f"Напоминание в {arg}.")


@router.message(Command("off"))
async def off(m: Message):
    await db.upsert_user(m.from_user.id, m.from_user.first_name or "")
    await db.set_settings(m.from_user.id, remind_on=False)
    await m.answer("Напоминания выключены. /on — включить.")


@router.message(Command("on"))
async def on(m: Message):
    await db.upsert_user(m.from_user.id, m.from_user.first_name or "")
    await db.set_settings(m.from_user.id, remind_on=True)
    await m.answer("Напоминания включены.")


@router.message(Command("join"))
async def join(m: Message, command: CommandObject):
    await db.upsert_user(m.from_user.id, m.from_user.first_name or "")
    if config.TEAM_CODE and (command.args or "").strip() == config.TEAM_CODE:
        await db.join_team(m.from_user.id)
        await m.answer("Ты в команде. Общая статистика — во вкладке «Команда».")
    else:
        await m.answer("Неверный код.")


async def reminder_loop(bot: Bot):
    while True:
        now = db.now_local()
        today_s, hhmm = now.date().isoformat(), now.strftime("%H:%M")
        for u in await db.due_reminders(hhmm, today_s):
            try:
                await bot.send_message(u["tg_id"], "Время для практики дня — это займёт 1–3 минуты.",
                                       reply_markup=kb())
            except Exception:
                pass
            await db.mark_reminded(u["tg_id"], today_s)
        await asyncio.sleep(30)


async def run_bot():
    bot = Bot(config.BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    try:
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(
            text="Holly", web_app=WebAppInfo(url=config.WEBAPP_URL)))
    except Exception:
        pass
    asyncio.create_task(reminder_loop(bot))
    await dp.start_polling(bot)
