# Библиотеки
# asyncio — позволяет работать асинхронно (одновременно обрабатывать много сообщений).
# Bot — объект, который связывает твой код с Telegram API.
# Dispatcher — “менеджер”, который распределяет входящие сообщения по функциям.
# types — содержит готовые классы для сообщений, кнопок и т. д.
import asyncio

import logging
import os
import re
import random
import json
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, types, Router, F
from aiogram.filters import Command, CommandObject
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import CallbackQuery

# Переменная токена для бота (Никому не давать)
# Токен теперь берём из переменной окружения BOT_TOKEN, чтобы не хранить секрет в коде.
TOKEN = "8359002600:AAHHwg4UsVpt-V3joanRr8gR_Gt3KzCQTKw" #OWN TOKE
# TOKEN = "8401208652:AAGD5UW9l2PbFINoXjUDMgmP9bHo81vpln8" #TEST TOKE
# TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "BOT_TOKEN не задан. Установи переменную окружения BOT_TOKEN "
        "(например, export BOT_TOKEN='...') перед запуском бота."
    )

bot = Bot(token=TOKEN)  # отвечает за отправку/получение сообщений.
dp = Dispatcher()  # отслеживает все события и вызывает нужные функции.
router = Router()  # основной роутер для всех хендлеров

            # Механика

DATA_FILE = "farm_data.json"
PROMO_FILE = "promo.json"

# --- Загрузка данных ---
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
        farm_data = {}
        # Конвертируем дату из строки в datetime
        for group_id, users in raw_data.items():
            farm_data[int(group_id)] = {}
            for user_id, data in users.items():
                farm_data[int(group_id)][int(user_id)] = {
                    "gardens": data["gardens"],
                    "last_farm": datetime.fromisoformat(data["last_farm"])
                }
else:
    farm_data = {}

# --- Загрузка промокодов ---
if os.path.exists(PROMO_FILE):
    with open(PROMO_FILE, "r", encoding="utf-8") as f:
        promo_codes = json.load(f)
else:
    promo_codes = {}

# --- Сохранение промокодов ---
def save_promos():
    with open(PROMO_FILE, "w", encoding="utf-8") as f:
        json.dump(promo_codes, f, ensure_ascii=False, indent=4)

# events

positive_events = [
    "🌿ФЕРМЕРСТВО🌸\n\n🐝 На ферму {user} прилетела счастливая пчёлка!\nОна принесла +{delta} весенних растений! 🌼✨\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌦️ Лёгкий дождик прошёл по огороду {user}.\nРастения напитались и выросли на +{delta}! 🌱💧\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌸 {user} загадал желание среди цветущих кустов.\nОно сбылось — +{delta} растений выросло! 🌟🌷\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🦋 Бабочка приземлилась на грядки {user}.\nРастения проснулись и прибавили +{delta}! 🦋🌿\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n☀️ Солнышко выглянуло над фермой {user}!\nОт тепла выросло +{delta} новых растений! ☀️🌱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🐇 Маленький зайчонок нашёл на ферме {user} зернышки!\nОн оставил +{delta} новых ростков! 🥕🌱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌷 {user} посадил новые семена весны.\nУрожай увеличился на +{delta}! 🌱🌼\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌈 После дождя на ферме {user} появилась радуга!\nРастения окрепли и выросли на +{delta}! 🌈🌱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🍯 Пчёлы принесли мёд для растений {user}.\nОни стали сильнее на +{delta}! 🐝🍃\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎵 {user} спел весеннюю песню растениям!\nОни подпели и выросли на +{delta}! 🎶🌿\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎨 {user} нарисовал яркую весеннюю картину.\nРастения вдохновились и выросли на +{delta}! 🖼️🌼\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🪴 {user} ухаживал за горшечными растениями.\nОни отблагодарили +{delta} новыми ростками! 🌱✨\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌱 {user} добавил удобрение в почву.\nРастения заколосились и выросли на +{delta}! 🌾🌿\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎉 На ферме {user} прошёл весенний праздник!\nПосле него выросло +{delta} растений! 🎊🌼\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🍰 {user} угостил растения сладким угощением!\nОни были в восторге и выросли на +{delta}! 🎂🌱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎬 На ферме {user} сняли весеннее видео!\nРастения сыграли главную роль и выросли на +{delta}! 🎥🌿\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎲 {user} сыграл в весеннюю игру с растениями!\nИгра закончилась +{delta} новыми ростками! 🎯🌱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🦋 На ферме {user} пролетел красивый мотылёк!\nРастения вдохновились и выросли на +{delta}! 🦋🌼\n\nТеперь на ферме {total} растений."
]

negative_events = [
    "🌿ФЕРМЕРСТВО🌸\n\n🌪️ Сильный весенний ветер сдул часть урожая на ферме {user}!\nУменьшилось -{delta} растений! 🍃💨\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🐛 Гусеницы устроили пир на грядках {user}!\nОни съели -{delta} растений! 🐛🌱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌧️ Ливень затопил грядки {user}!\nЗатонуло -{delta} растений! 🌧️💦\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎆 Праздничный салют попал не в ту сторону!\nОн спалил -{delta} растений! 💥🔥\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🍾 {user} слишком сильно встряхнул бутылку лимонада!\nПена залетела на грядки — -{delta} растений! 🥤💥\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🐇 Зайчонок перепутал дорожки на ферме {user}!\nОн растоптал -{delta} растений! 🐇💨\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🐝 Улья с пчёлами прилетели не вовремя!\nПчёлы перепутали цветы, и -{delta} растений погибло. 🐝😥\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎩 Фокусник {user} промахнулся своим трюком!\nИсчезло -{delta} растений! 🎩✨\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🔥 Костер на ферме {user} разгорелся!\nОгонь уничтожил -{delta} растений! 🔥🌿\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🦗 Сверчки ночью разбудили растения.\nОни не успели восстановиться и -{delta} завяло! 🦗🌱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n💨 Хлопушка сработала слишком громко!\nРастения испугались и -{delta} завяло! 💥😱\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎁 {user} открыл подарок неаккуратно!\nКонфетти забросило грядки — -{delta} растений! 🎀💨\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎵 Весенняя песня {user} была очень громкой!\nРастения не выдержали и -{delta} засохло! 🎶🔊\n\nТеперь на ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n😴 {user} проспал начало весны!\nПока спал, -{delta} растений завяло! 😴🌱\n\nТеперь на ферме {total} растений."
]


neutral_events = [
    "🌿ФЕРМЕРСТВО🌸\n\n🌸 На ферму {user} прилетел весенний ангел! 👼\nОн полюбовался растениями и улетел.\n\nКоличество растений на ферме — {total} 🌿",
    "🌿ФЕРМЕРСТВО🌸\n\n🌼 {user} посадил цветы в огороде! 🌷\nЦветы получились красивыми, но растения не изменились.\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎁 {user} нашёл спрятанный садовый инструмент! 🧰\nЭто вдохновило растения и увеличило урожай на +{delta}!\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌈 Над фермой {user} пролетела радуга! 🌈\nРастения полюбовались и выросли на +{delta}!\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎵 {user} весь день слушал весенние песни! 🎶\nРастения тоже слушали, но не выросли.\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎪 На ферму {user} приехал весенний цирк! 🎭\nРастения посмотрели представление и выросли на +{delta}! 🎉\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🦋 На ферме {user} ожила бабочка! 🦋\nОна потанцевала, но растения остались прежними.\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎨 {user} украсил ферму яркими гирляндами! 💡\nРастения оценили красоту и выросли на +{delta}! ✨\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎬 На ферме {user} снимали весенний клип! 🎥\nРастения снялись в массовке, но не выросли 😅\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🍰 {user} испёк весенний пирожок! 🥧\nРастения почувствовали запах и выросли на +{delta}! 🌱\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎲 {user} играл в весенние игры! 🎯\nРастения наблюдали, но ничего не изменилось.\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🌟 На ферме {user} зажгли огоньки! ✨\nОни светили всю ночь, но растения не выросли.\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🎊 {user} запустил конфетти! 💥\nРазноцветные хлопья разлетелись, но растения остались прежними.\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n🦌 Лань пробежала по ферме {user}! 🦌\nОна привела гостей, но ничего не изменилось.\n\nНа ферме {total} растений.",
    "🌿ФЕРМЕРСТВО🌸\n\n👩‍🌾 Весенний садовник заглянул на ферму {user}! 🌿\nОн проверил растения и улетел. Урожай цел — {total}! 🌼"
]


# Хранилище данных в памяти
# farm_data = {}

# --- Функция сохранения ---
def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {
                str(group_id): {
                    str(user_id): {
                        "gardens": data["gardens"],
                        "last_farm": data["last_farm"].isoformat()
                    } for user_id, data in users.items()
                } for group_id, users in farm_data.items()
            },
            f,
            ensure_ascii=False,
            indent=4
        )

# --- /farm ---
@dp.message(Command("farm"))
async def farm_handler(message: types.Message):
    if message.chat.type == "private":
        kb = InlineKeyboardBuilder()
        kb.button(
            text="➕ Пригласить бота в группу",
            url=f"https://t.me/{(await bot.me()).username}?startgroup=true"
        )
        await message.answer(
            "Я работаю только в группах. 🌱\nДобавьте меня в желаемую группу 🚜",
            reply_markup=kb.as_markup()
        )
        return

    group_id = message.chat.id
    user_id = message.from_user.id
    now = datetime.now()

    if group_id not in farm_data:
        farm_data[group_id] = {}
    if user_id not in farm_data[group_id]:
        farm_data[group_id][user_id] = {"gardens": 0, "last_farm": now - timedelta(days=1)}

    user = farm_data[group_id][user_id]

    if now - user["last_farm"] < timedelta(hours=24):
        remaining = timedelta(hours=24) - (now - user["last_farm"])
        hours = remaining.seconds // 3600
        minutes = (remaining.seconds % 3600) // 60
        await message.reply(f"🌿 ВЕСЕННЕЕ ФЕРМЕРСТВО 🌸\n\n🐝 Пчёлки трудятся на полную и вернутся через {hours}ч {minutes}м. 🌼")
        return

    delta = random.randint(-3, 5)
    user["gardens"] += delta
    user["last_farm"] = now
    total = user["gardens"]
    username = message.from_user.first_name

    if delta > 0:
        template = random.choice(positive_events)
    elif delta < 0:
        template = random.choice(negative_events)
    else:
        template = random.choice(neutral_events)

    await message.reply(template.format(user=username, delta=abs(delta), total=total))
    save_data()

#/start
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    if message.chat.type == "private":  # проверяем, личные сообщения ли это
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        kb = InlineKeyboardBuilder() #Кнопка в лс чтобы добавить в группу
        kb.button(
            text="➕ Пригласить бота в группу",
            url=f"https://t.me/{(await bot.me()).username}?startgroup=true"
        )

        await message.answer( # Это текст, который отвечает бот в лс
            "Оо, неужели у нас появится очередной Фермер? 🧑‍🌾\n\n"
            "Добавьте меня в желаемую группу 🌱,\n"
            "Прежде чем вы начнёте строить свою ферму! 🚜✨",
            reply_markup=kb.as_markup()
        )
    else:
        await message.reply( # Это текст, который отвечает бот в группах
            "🌱 Уважаемые фермеры!\nДобро пожаловать в Plant World! 🚜\n\n"
            "Напишите команду - /help,\nЧтобы посмотреть на ваши возможности. 🌱"
        )

#/help
@dp.message(Command("help"))
async def help(message: types.Message):
    if message.chat.type == "private":  # проверяем, личные сообщения ли это
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        kb = InlineKeyboardBuilder() #Кнопка в лс чтобы добавить в группу
        kb.button(
            text="➕ Пригласить бота в группу",
            url=f"https://t.me/{(await bot.me()).username}?startgroup=true"
        )

        await message.answer( # Это текст, который отвечает бот в лс
            "Оо, неужели у нас появится очередной Фермер? 🧑‍🌾\n\n"
            "Это круто, Я работаю только в группах. 🌱\n"
            "Добавьте меня в желаемую группу,\n"
            "Прежде чем вы начнёте строить свою ферму! 🚜✨",
            reply_markup=kb.as_markup()
        )
    else:
        await message.reply( # Это текст, который отвечает бот в группах
            "🌸 Весеннее приветствие! 🌼 \n🌱Вот список доступных команд:"
            "\n"
            "\n⭐НОВОЕ⭐ :\n⭐/duel - Бросить азартный вызов другому фермеру. ⭐"
            "\n"
            "\n☀️ /farm - Вырастить/Выкопать растение на ферме."
            "\n☀️ /balance - Узнать личное количество растений на ферме."
            "\n☀️ /top - Список лучших фермеров в группе."
            "\n☀️ /global_top - Глобальный список самых лучших фермеров в мире."
            "\n☀️ /promo - Использовать секретный промокод\n(Можно найти в нашем канале)"
            "\n\n🗝️ В РАЗРАБОТКЕ:"
            "\n🌑 /sell - Продать урожай и заработать деньги."
            "\n🌑 /shop - Приобрести *плюшки* в магазине."
            "\n🌑 /rebirth - Выкопать все грядки и начать выращивать ферму заново, получив награду."
            "\n"
            "\nНаш канал с обновлениями и промокодами: @plantworld_news ⭐"
            # "\nСвязь с разработчиками: @plantworld_news"
        )

# --- /top (только в группе) ---
@dp.message(Command("top"))
async def top_group(message: types.Message):
    group_id = message.chat.id
    if group_id not in farm_data or not farm_data[group_id]:
        await message.reply("🌱 Пока нет данных о фермерах в этой группе.\nДля начала сыграйте с помощью /farm.")
        return

    sorted_users = sorted(farm_data[group_id].items(), key=lambda x: x[1]["gardens"], reverse=True)
    top5 = sorted_users[:5]

    text = "🏆 ЛУЧШИЕ ФЕРМЕРЫ ГРУППЫ 🏆:\n\n"
    for i, (user_id, data) in enumerate(top5, start=1):
        try:
            user_obj = await bot.get_chat(user_id)
            username = user_obj.first_name
        except:
            username = f"ID {user_id}"
        text += f"{i}. {username} — {data['gardens']} 🌿\n"

    await message.reply(text)

# --- /global_top ---
@dp.message(Command("global_top"))
async def top_global(message: types.Message):
    all_users = {}
    for users in farm_data.values():
        for user_id, data in users.items():
            if user_id not in all_users:
                all_users[user_id] = 0
            all_users[user_id] += data["gardens"]

    if not all_users:
        await message.reply("🌱 Пока нет данных о фермерах.")
        return

    sorted_users = sorted(all_users.items(), key=lambda x: x[1], reverse=True)[:5]
    text = "🌏🏆 ЛУЧШИЕ ФЕРМЕРЫ СО ВСЕГО МИРА 🏆🌏:\n\n"
    for i, (user_id, gardens) in enumerate(sorted_users, start=1):
        try:
            user_obj = await bot.get_chat(user_id)
            username = user_obj.first_name
        except:
            username = f"ID {user_id}"
        text += f"{i}. {username} — {gardens} 🌿\n"
    await message.reply(text)

# PROMO_CODES = {
#     "открытие": 15
# }

@dp.message(Command("promo"))
async def promo_handler(message: types.Message, command: CommandObject):
    if message.chat.type == "private":
        await message.reply("❌ Промокоды можно активировать только в группах!")
        return

    if not command.args:
        await message.reply("🔑 ПРОМОКОДЫ 🔑\n\n⚠️ Используйте: /promo <код>")
        return

    group_id = message.chat.id
    user_id = message.from_user.id
    code = command.args.strip()

    if code not in promo_codes:
        await message.reply("🔑 ПРОМОКОДЫ 🔑\n\n❌ Неверный или несуществующий промокод.")
        return

    promo = promo_codes[code]
    if user_id in promo["used_by"]:
        await message.reply("🔑 ПРОМОКОДЫ 🔑\n\n⚠️ Вы уже использовали этот промокод!")
        return

    # Проверка юзера в ферме
    now = datetime.now()
    if group_id not in farm_data:
        farm_data[group_id] = {}
    if user_id not in farm_data[group_id]:
        farm_data[group_id][user_id] = {"gardens": 0, "last_farm": now - timedelta(days=1)}

    farm_data[group_id][user_id]["gardens"] += promo["gardens"]
    promo["used_by"].append(user_id)
    save_data()
    save_promos()

    await message.reply(
        f"🔑 ПРОМОКОДЫ 🔑\n\n🎉 Поздравляем, {message.from_user.first_name}!\n"
        f"Вы активировали промокод и получили +{promo['gardens']} растений! 🌿"
    )

@dp.message(Command("top"))
async def top_group_handler(message: types.Message):
    # Показываем топ только по текущей группе
    if message.chat.type == "private":
        kb = InlineKeyboardBuilder()
        kb.button(
            text="➕ Пригласить бота в группу",
            url=f"https://t.me/{(await bot.get_me()).username}?startgroup=true"
        )
        await message.answer(
            "Я работаю только в группах. 🌱\nДобавьте меня в группу, чтобы увидеть топ.",
            reply_markup=kb.as_markup()
        )
        return

    group_id = message.chat.id
    if group_id not in farm_data or not farm_data[group_id]:
        await message.reply("🌱 Пока нет данных о фермерах в этой группе.\nДля начала сыграйте с помощью /farm.")
        return

    sorted_users = sorted(farm_data[group_id].items(), key=lambda x: x[1]["gardens"], reverse=True)[:10]
    text = "🏆 ЛУЧШИЕ ФЕРМЕРЫ ГРУППЫ 🏆:\n\n"
    for i, (uid, data) in enumerate(sorted_users, start=1):
        try:
            u = await bot.get_chat(uid)
            name = u.first_name or u.username or str(uid)
        except Exception:
            name = f"ID {uid}"
        text += f"{i}. {name} — {data['gardens']} 🌿\n"
    await message.reply(text)


@dp.message(Command("global_top"))
async def global_top_handler(message: types.Message):
    # Глобальный топ по всем группам (суммируем по user_id)
    all_users = {}
    for users in farm_data.values():
        for uid, data in users.items():
            all_users[uid] = all_users.get(uid, 0) + data.get("gardens", 0)

    if not all_users:
        await message.reply("🌱 Пока нет данных о фермерах.")
        return

    sorted_all = sorted(all_users.items(), key=lambda x: x[1], reverse=True)[:10]
    text = "🏆 Глобальный топ фермеров:\n\n"
    for i, (uid, gardens) in enumerate(sorted_all, start=1):
        try:
            u = await bot.get_chat(uid)
            name = u.first_name or u.username or str(uid)
        except Exception:
            name = f"ID {uid}"
        text += f"{i}. {name} — {gardens} 🌿\n"
    await message.reply(text)


@dp.message(Command("balance"))
async def balance_handler(message: types.Message):
    if message.chat.type == "private":
        await message.reply("❌ Команда /balance работает только в группе.")
        return

    group_id = message.chat.id
    user_id = message.from_user.id
    if group_id not in farm_data or user_id not in farm_data[group_id]:
        await message.reply("🌿 ЭКОНОМИКА 🌿\n\nУ вас пока нет растений. \nИспользуйте /farm или /promo чтобы начать.")
        return

    gardens = farm_data[group_id][user_id].get("gardens", 0)
    await message.reply(f"🌿 ЭКОНОМИКА 🌿\n\nРастений на вашей ферме: {gardens}.\nИспользуйте /farm, чтобы вырастить больше! 🚜\n\nВы также можете попробовать выиграть фермеров в /duel 😉")

# DUELS

logging.basicConfig(level=logging.INFO)

# состояние ожидания подтверждения: ключ без двоеточий во избежание путаницы
PENDING_DUELS: dict[str, dict] = {}   # key="g|a|b" -> {stake, created_at}
DUEL_TIMEOUT_SEC = 120
CB_PREFIX = "duel"  # префикс для callback_data

def _ensure_user(group_id: int, user_id: int):
    if group_id not in farm_data:
        farm_data[group_id] = {}
    if user_id not in farm_data[group_id]:
        farm_data[group_id][user_id] = {
            "gardens": 0,
            "last_farm": datetime.now() - timedelta(days=1),
        }

def _mk_key(group_id: int, a_id: int, b_id: int) -> str:
    a, b = sorted((a_id, b_id))
    return f"{group_id}|{a}|{b}"

def _expire_old():
    now = datetime.now()
    for k in list(PENDING_DUELS.keys()):
        if (now - PENDING_DUELS[k]["created_at"]).total_seconds() > DUEL_TIMEOUT_SEC:
            del PENDING_DUELS[k]

async def _parse_duel_args(message: types.Message) -> tuple[int | None, int | None, str | None]:
    """
    Возвращает (opponent_id, stake, err_msg).
    err_msg != None — значит, что-то не распарсилось (скажет что именно).
    Поддерживает:
      • reply + /duel <ставка>
      • /duel @username <ставка>  или  /duel <ставка> @username
      • /duel <ставка> c text_mention
      • Скобки/знаки вокруг числа: (10), 10,, ставка=10 и т.п.
    """
    text = message.text or ""
    parts = text.split()
    if parts and parts[0].startswith("/duel"):  # /duel или /duel@BotName
        parts = parts[1:]

    opponent_id: int | None = None
    stake: int | None = None
    username_token: str | None = None

    # 1) reply даёт сразу user_id
    if message.reply_to_message:
        opponent_id = message.reply_to_message.from_user.id

    # 2) entities: text_mention -> id; mention -> @username по оффсетам
    mention_from_entities = None
    if message.entities:
        for ent in message.entities:
            if ent.type == "text_mention" and getattr(ent, "user", None) and opponent_id is None:
                opponent_id = ent.user.id
            elif ent.type == "mention" and mention_from_entities is None:
                try:
                    mention_from_entities = text[ent.offset: ent.offset + ent.length]  # например "@user"
                except Exception:
                    pass

    # 3) из текста: найдём первый @username и первое число (в любом порядке)
    for p in parts:
        if username_token is None and p.startswith("@"):
            username_token = p
        if stake is None:
            m = re.search(r"\d+", p)  # выдёргиваем число даже из "(10)", "ставка=10", "10,"
            if m:
                try:
                    stake = int(m.group(0))
                except ValueError:
                    pass

    # приоритет mention из entities
    if username_token is None and mention_from_entities:
        username_token = mention_from_entities

    # 4) если не reply/text_mention — резолвим @username через bot.get_chat
    if opponent_id is None and username_token:
        try:
            chat = await bot.get_chat(username_token)
            opponent_id = chat.id
        except Exception:
            return None, stake, f"🎲 ИГРА В КОСТИ 🎲\n\nУважаемый Фермер! 🧑‍🌾\n\nЧтобы вызвать другого фермера на дуэль,\nОтветьте на его сообщение и воспользуйтесь командой:\n\n/duel (Количество Растений 🪲)"

    # 5) ошибки по делу
    if opponent_id is None and not username_token and not message.reply_to_message:
        return None, stake, "Чтобы вызвать фермера на игру в кости - ответьте на его сообщение,\nПрописав команду /duel ставка"
    if stake is None:
        return opponent_id, None, "🎲 ИГРА В КОСТИ 🎲\n\nОй-ой! 😳\nКажись, такого числа не существует ..\n\nПопробуйте написать другое число. 🧑‍💻"

    return opponent_id, stake, None

logging.basicConfig(level=logging.INFO)

PENDING_DUELS: dict[str, dict] = {}          # key="group|a|b" -> {stake, created_at}
DUEL_TIMEOUT_SEC = 120
CB_PREFIX = "duel"

def _ensure_user(group_id: int, user_id: int):
    if group_id not in farm_data:
        farm_data[group_id] = {}
    if user_id not in farm_data[group_id]:
        farm_data[group_id][user_id] = {
            "gardens": 0,
            "last_farm": datetime.now() - timedelta(days=1),
        }

def _mk_key(group_id: int, a_id: int, b_id: int) -> str:
    a, b = sorted((a_id, b_id))
    return f"{group_id}|{a}|{b}"

def _expire_old():
    now = datetime.now()
    for k in list(PENDING_DUELS.keys()):
        if (now - PENDING_DUELS[k]["created_at"]).total_seconds() > DUEL_TIMEOUT_SEC:
            del PENDING_DUELS[k]

async def _parse_duel_args(message: types.Message) -> tuple[int | None, int | None, str | None]:
    """
    Возвращает (opponent_id, stake, err_msg).
    Поддерживает:
      • reply + /duel <ставка>
      • /duel @username <ставка>  или  /duel <ставка> @username
      • text_mention (клик по контакту)
      • (10), 10,, ставка=10 — число вытаскивается из токенов
    """
    text = message.text or ""
    parts = text.split()
    if parts and parts[0].startswith("/duel"):  # /duel или /duel@BotName
        parts = parts[1:]

    opponent_id: int | None = None
    stake: int | None = None
    username_token: str | None = None

    # 1) reply — сразу id
    if message.reply_to_message:
        opponent_id = message.reply_to_message.from_user.id

    # 2) entities: text_mention -> id; mention -> @username
    mention_from_entities = None
    if message.entities:
        for ent in message.entities:
            if ent.type == "text_mention" and getattr(ent, "user", None) and opponent_id is None:
                opponent_id = ent.user.id
            elif ent.type == "mention" and mention_from_entities is None:
                try:
                    mention_from_entities = text[ent.offset: ent.offset + ent.length]  # "@user"
                except Exception:
                    pass

    # 3) из текста: первый @username и первое число (в любом порядке)
    for p in parts:
        if username_token is None and p.startswith("@"):
            username_token = p
        if stake is None:
            m = re.search(r"\d+", p)
            if m:
                try:
                    stake = int(m.group(0))
                except ValueError:
                    pass

    if username_token is None and mention_from_entities:
        username_token = mention_from_entities

    # 4) если соперник пока неизвестен — резолвим @username → id
    if opponent_id is None and username_token:
        try:
            chat = await bot.get_chat(username_token)  # принимает "@username"
            opponent_id = chat.id
        except Exception as e:
            return None, stake, f"🎲 ИГРА В КОСТИ 🎲\n\nУважаемый Фермер! 🧑‍🌾\n\nЧтобы вызвать другого фермера на дуэль,\nОтветьте на его сообщение и воспользуйтесь командой:\n\n/duel (Количество Растений 🪲)"

    # 5) явные ошибки
    if opponent_id is None and not username_token and not message.reply_to_message:
        return None, stake, "🎲 ИГРА В КОСТИ 🎲\n\nУважаемый Фермер! 🧑‍🌾\n\nЧтобы вызвать другого фермера на дуэль,\nОтветьте на его сообщение и воспользуйтесь командой:\n\n/duel (Количество Растений 🪲)"
    if stake is None:
        return opponent_id, None, "🎲 ИГРА В КОСТИ 🎲\n\nОй-ой! 😳\nКажись, такого числа не существует ..\n\nПопробуйте написать другое число. 🧑‍💻"

    return opponent_id, stake, None

async def _duel_entry(message: types.Message):
    # единая точка входа для двух хендлеров ниже
    try:
        if message.chat.type == "private":
            await message.reply("❌ Дуэли доступны только в группах.")
            return

        group_id = message.chat.id
        challenger_id = message.from_user.id

        opponent_id, stake, err = await _parse_duel_args(message)
        if err:
            await message.reply(err, parse_mode="Markdown")
            return

        if stake <= 0:
            await message.reply("⚠️ Ставка должна быть положительным числом.")
            return
        if opponent_id == challenger_id:
            await message.reply("🎲 ИГРА В КОСТИ 🎲\n\nУважаемый фермер! 🧑‍🌾\nВы не можете вызвать сами себя на дуэль. 😹\nПопробуйте выбрать другого фермера!")
            return

        _ensure_user(group_id, challenger_id)
        _ensure_user(group_id, opponent_id)

        if farm_data[group_id][challenger_id]["gardens"] < stake:
            await message.reply("🎲 ИГРА В КОСТИ 🎲\n\nХэй, Фермер! 🧑‍🌾\nНа вашей ферме недостаточно растений, попробуйте выбрать другую ставку.\n\nЧтобы проверить ваше количество растений, используйте\n/balance")
            return

        _expire_old()
        key = _mk_key(group_id, challenger_id, opponent_id)
        if key in PENDING_DUELS:
            await message.reply("🎲 ИГРА В КОСТИ 🎲\n\n Между вами уже есть активная дуэль. ⏳\nПодождите ответа соперника.")
            return

        PENDING_DUELS[key] = {"stake": int(stake), "created_at": datetime.now()}

        a_name = message.from_user.first_name or message.from_user.username or str(challenger_id)
        try:
            b_chat = await bot.get_chat(opponent_id)
            b_name = b_chat.first_name or b_chat.username or str(opponent_id)
        except Exception:
            b_name = str(opponent_id)

        cb_accept = f"{CB_PREFIX}|accept|{group_id}|{challenger_id}|{opponent_id}|{stake}"
        cb_decline = f"{CB_PREFIX}|decline|{group_id}|{challenger_id}|{opponent_id}|{stake}"

        kb = InlineKeyboardBuilder()
        kb.button(text="✅ ПРИНЯТЬ", callback_data=cb_accept)
        kb.button(text="❌ ОТКЛОНИТЬ", callback_data=cb_decline)
        kb.adjust(2)

        await message.reply(
            f"🎲 ИГРА В КОСТИ 🎲\n\n{a_name} вызывает {b_name} сыграть в Кости.\nНа столе лежит {stake} растений 🌿\n"
            f"\nУ фермера {b_name} есть {DUEL_TIMEOUT_SEC//60} мин., чтобы ответить на предложение. ⌚",
            reply_markup=kb.as_markup()
        )
    except Exception as e:
        logging.exception("duel_entry fatal")
        await message.reply(f"❌ Внутренняя ошибка дуэли: {e}")

# Хендлер 1: обычная команда
@dp.message(Command("duel"))
async def duel_cmd(message: types.Message):
    await _duel_entry(message)

# Хендлер 2: на случай /duel@BotName и кривых клиентов
@dp.message(F.text.regexp(r"^/duel(?:@\w+)?(?:\s|$)"))
async def duel_regexp(message: types.Message):
    await _duel_entry(message)

@dp.callback_query(F.data.startswith(f"{CB_PREFIX}|"))
async def duel_callbacks(cb: CallbackQuery):
    try:
        parts = cb.data.split("|")  # duel|action|group|a|b|stake
        if len(parts) != 6:
            await cb.answer("Некорректные данные.", show_alert=True)
            return

        _, action, g_str, a_str, b_str, s_str = parts
        group_id = int(g_str); a_id = int(a_str); b_id = int(b_str); stake = int(s_str)

        _expire_old()
        key = _mk_key(group_id, a_id, b_id)
        duel = PENDING_DUELS.get(key)
        if not duel:
            await cb.answer("\nОй-ой! 🧑‍🌾\n\n⏱️ Время на принятие дуэли прошло!\nКак насчёт попробовать сыграть снова? 😉", show_alert=True)
            return

        if cb.from_user.id != b_id:
            await cb.answer("Ой-ой! 🧑‍🌾\n\nВы не можете сделать это.\nКажись, дуэль кинули другому игроку.", show_alert=True)
            return

        if action == "decline":
            del PENDING_DUELS[key]
            a_name = (await bot.get_chat(a_id)).first_name or str(a_id)
            b_name = (await bot.get_chat(b_id)).first_name or str(b_id)
            await cb.message.edit_text(f"🎲 ИГРА В КОСТИ 🎲\n\nФермер {b_name} отклонил дуэль от {a_name}.🧑‍🌾\nВидимо, сегодня он не в настроении..")
            await cb.answer("Дуэль отклонена.")
            return

        if action == "accept":
            _ensure_user(group_id, a_id)
            _ensure_user(group_id, b_id)

            a_bal = farm_data[group_id][a_id]["gardens"]
            b_bal = farm_data[group_id][b_id]["gardens"]

            if a_bal < stake:
                del PENDING_DUELS[key]
                await cb.message.edit_text("🎲 ИГРА В КОСТИ 🎲\n\nУ инициатора дуэли недостаточно растений. Дуэль отменена.\n\nПопробуйте сменить ставку! 😉")
                await cb.answer()
                return
            if b_bal < stake:
                del PENDING_DUELS[key]
                await cb.message.edit_text("🎲 ИГРА В КОСТИ 🎲\n\nСегодня у соперника недостаточно растений. Дуэль отменена.\n\nПопробуйте сменить ставку! 😉")
                await cb.answer()
                return

            a_roll = random.randint(1, 6)
            b_roll = random.randint(1, 6)

            if a_roll == b_roll:
                del PENDING_DUELS[key]
                await cb.message.edit_text(f"🎲 ИГРА В КОСТИ 🎲\n\nНичья! {a_roll} : {b_roll}\nСтавка {stake} 🌿 возвращена игрокам.")
                await cb.answer("Ничья.")
                return

            if a_roll > b_roll:
                winner_id, loser_id = a_id, b_id
                winner_roll, loser_roll = a_roll, b_roll
            else:
                winner_id, loser_id = b_id, a_id
                winner_roll, loser_roll = b_roll, a_roll

            farm_data[group_id][winner_id]["gardens"] += stake
            farm_data[group_id][loser_id]["gardens"] = max(0, farm_data[group_id][loser_id]["gardens"] - stake)
            save_data()

            w_name = (await bot.get_chat(winner_id)).first_name or str(winner_id)
            l_name = (await bot.get_chat(loser_id)).first_name or str(loser_id)

            del PENDING_DUELS[key]
            await cb.message.edit_text(
                "🎲 ИГРА В КОСТИ 🎲\n\n"
                f"{w_name} бросил кубик на стол, выпало число - **{winner_roll}**,\n{l_name} тоже бросил кубик на стол, выпало число - **{loser_roll}**\n\n"
                f"На огород фермера {w_name} привезли +{stake} растений🌿,\nУ фермера {l_name} отобрали -{stake} растений 🌿\n\nПобеду одержал фермер - {w_name}! 🏆",
                parse_mode="Markdown"
            )
            await cb.answer("Дуэль завершена!")
    except Exception as e:
        logging.exception("duel_callbacks fatal")
        await cb.answer(f"Ошибка дуэли: {e}", show_alert=True)

# DUELS

logging.basicConfig(level=logging.INFO)

PENDING_DUELS: dict[str, dict] = {}
DUEL_TIMEOUT_SEC = 120
CB_PREFIX = "duel"

def _ensure_user(group_id: int, user_id: int):
    if group_id not in farm_data:
        farm_data[group_id] = {}
    if user_id not in farm_data[group_id]:
        farm_data[group_id][user_id] = {
            "gardens": 0,
            "last_farm": datetime.now() - timedelta(days=1),
        }

def _mk_key(group_id: int, a_id: int, b_id: int) -> str:
    a, b = sorted((a_id, b_id))
    return f"{group_id}|{a}|{b}"

def _expire_old():
    now = datetime.now()
    for k in list(PENDING_DUELS.keys()):
        if (now - PENDING_DUELS[k]["created_at"]).total_seconds() > DUEL_TIMEOUT_SEC:
            del PENDING_DUELS[k]


@dp.message(Command("duel"))
async def duel_start(message):
    if message.chat.type == "private":
        await message.reply("❌ Дуэли доступны только в группах.")
        return

    if not message.reply_to_message:
        await message.reply("⚔️ Ответь на сообщение соперника и напиши `/duel <ставка>`", parse_mode="Markdown")
        return

    parts = message.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.reply("⚠️ Укажи ставку числом. Пример: `/duel 10`", parse_mode="Markdown")
        return

    stake = int(parts[1])
    if stake <= 0:
        await message.reply("⚠️ Ставка должна быть положительным числом.")
        return

    group_id = message.chat.id
    challenger_id = message.from_user.id
    opponent_id = message.reply_to_message.from_user.id

    if challenger_id == opponent_id:
        await message.reply("🎲 ИГРА В КОСТИ 🎲\n\nУважаемый фермер! 🧑‍🌾\nВы не можете вызвать сами себя на дуэль. 😹\n\nПопробуйте выбрать другого фермера!")
        return

    _ensure_user(group_id, challenger_id)
    _ensure_user(group_id, opponent_id)

    if farm_data[group_id][challenger_id]["gardens"] < stake:
        await message.reply("🎲 ИГРА В КОСТИ 🎲\n\nХэй, Фермер! 🧑‍🌾\nНа вашей ферме недостаточно растений, попробуйте выбрать другую ставку.\n\nЧтобы проверить ваше количество растений, используйте\n/balance")
        return

    _expire_old()
    key = _mk_key(group_id, challenger_id, opponent_id)
    if key in PENDING_DUELS:
        await message.reply("🎲 ИГРА В КОСТИ 🎲\n\n Между вами уже есть активная дуэль. ⏳\nПодождите ответа соперника.")
        return

    PENDING_DUELS[key] = {"stake": stake, "created_at": datetime.now()}

    a_name = message.from_user.first_name or str(challenger_id)
    b_name = message.reply_to_message.from_user.first_name or str(opponent_id)

    cb_accept = f"{CB_PREFIX}|accept|{group_id}|{challenger_id}|{opponent_id}|{stake}"
    cb_decline = f"{CB_PREFIX}|decline|{group_id}|{challenger_id}|{opponent_id}|{stake}"

    kb = InlineKeyboardBuilder()
    kb.button(text="✅ ПРИНЯТЬ", callback_data=cb_accept)
    kb.button(text="❌ ОТКЛОНИТЬ", callback_data=cb_decline)
    kb.adjust(2)

    await message.reply(
        f"⚔️ Дуэль! {a_name} вызывает {b_name} на ставку {stake} 🌿\n"
        f"{b_name}, у тебя {DUEL_TIMEOUT_SEC//60} мин., чтобы ответить.",
        reply_markup=kb.as_markup()
    )


@dp.callback_query(F.data.startswith(f"{CB_PREFIX}|"))
async def duel_callbacks(cb: CallbackQuery):
    parts = cb.data.split("|")
    if len(parts) != 6:
        await cb.answer("Некорректные данные.", show_alert=True)
        return

    _, action, g_str, a_str, b_str, s_str = parts
    group_id = int(g_str)
    a_id = int(a_str)
    b_id = int(b_str)
    stake = int(s_str)

    _expire_old()
    key = _mk_key(group_id, a_id, b_id)
    duel = PENDING_DUELS.get(key)
    if not duel:
        await cb.answer("⏱️ Дуэль истекла или уже завершена.", show_alert=True)
        return

    if cb.from_user.id != b_id:
        await cb.answer("Ой-ой! 🧑‍🌾\n\nВы не можете сделать это.\nКажись, дуэль кинули другому игроку.", show_alert=True)
        return

    if action == "decline":
        del PENDING_DUELS[key]
        a_name = (await bot.get_chat(a_id)).first_name or str(a_id)
        b_name = (await bot.get_chat(b_id)).first_name or str(b_id)
        await cb.message.edit_text(f"🎲 ИГРА В КОСТИ 🎲\n\nФермер {b_name} отклонил дуэль от {a_name}.🧑‍🌾\nВидимо, сегодня он не в настроении..")
        await cb.answer("Дуэль отклонена.")
        return

    if action == "accept":
        _ensure_user(group_id, a_id)
        _ensure_user(group_id, b_id)

        a_bal = farm_data[group_id][a_id]["gardens"]
        b_bal = farm_data[group_id][b_id]["gardens"]

        if a_bal < stake:
            del PENDING_DUELS[key]
            await cb.message.edit_text("🎲 ИГРА В КОСТИ 🎲\n\nУ инициатора недостаточно растений. Дуэль отменена.\n\nПопробуйте сменить ставку! 😉")
            return
        if b_bal < stake:
            del PENDING_DUELS[key]
            await cb.message.edit_text("🎲 ИГРА В КОСТИ 🎲\n\nСегодня у соперника недостаточно растений. Дуэль отменена.\n\nПопробуйте сменить ставку! 😉")
            return

        a_roll = random.randint(1, 6)
        b_roll = random.randint(1, 6)

        if a_roll == b_roll:
            del PENDING_DUELS[key]
            await cb.message.edit_text(f"🎲 ИГРА В КОСТИ 🎲\n\nНичья! {a_roll} : {b_roll}\nСтавка {stake} 🌿 возвращена игрокам.")
            return

        if a_roll > b_roll:
            winner_id, loser_id = a_id, b_id
            winner_roll, loser_roll = a_roll, b_roll
        else:
            winner_id, loser_id = b_id, a_id
            winner_roll, loser_roll = b_roll, a_roll

        farm_data[group_id][winner_id]["gardens"] += stake
        farm_data[group_id][loser_id]["gardens"] = max(
            0, farm_data[group_id][loser_id]["gardens"] - stake
        )
        save_data()

        w_name = (await bot.get_chat(winner_id)).first_name or str(winner_id)
        l_name = (await bot.get_chat(loser_id)).first_name or str(loser_id)

        del PENDING_DUELS[key]
        await cb.message.edit_text(
            "🎲 ИГРА В КОСТИ 🎲\n\n"
                f"{w_name} бросил кубик на стол, выпало число - **{winner_roll}**,\n{l_name} тоже бросил кубик на стол, выпало число - **{loser_roll}**\n\n"
                f"На огород фермера {w_name} привезли +{stake} растений🌿,\nУ фермера {l_name} отобрали -{stake} растений 🌿\n\n\nПобеду одержал фермер - {w_name}! 🏆",
            parse_mode="Markdown"
        )
        await cb.answer("Дуэль завершена!")

# Не чіпаєм, це шоб бот норм працював
async def main():
    await dp.start_polling(bot)
if __name__ == "__main__":

    asyncio.run(main())