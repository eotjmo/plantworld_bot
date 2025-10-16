# Библиотеки
# asyncio — позволяет работать асинхронно (одновременно обрабатывать много сообщений).
# Bot — объект, который связывает твой код с Telegram API.
# Dispatcher — “менеджер”, который распределяет входящие сообщения по функциям.
# types — содержит готовые классы для сообщений, кнопок и т. д.
import asyncio
from aiogram import Bot, Dispatcher, types, Router, F
from aiogram.filters import Command, CommandObject
from aiogram.utils.keyboard import InlineKeyboardBuilder
import random
from datetime import datetime, timedelta
import json, os
# Переменная токена для бота (Никому не давать)
TOKEN = "8359002600:AAHHwg4UsVpt-V3joanRr8gR_Gt3KzCQTKw"
bot = Bot(token=TOKEN) #отвечает за отправку/получение сообщений.
dp = Dispatcher() #отслеживает все события и вызывает нужные функции.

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
    "Ух ты! 🌟 Фермер {user} за ночь вырастил +{delta} помидоров!\nТеперь на ферме целых {total} растений! 🌱",
    "{user} полил грядку волшебной водой 💧.\nУрожай вырос на +{delta}!\nТеперь на ферме {total} растений.",
    "Фермер {user} нашёл старое бабушкино удобрение 🌿.\nУрожай увеличился на +{delta}!\nТеперь на ферме {total} растений.",
    "На поле фермера {user} налетел весёлый дождик 🌧️.\nВыросло +{delta} новых растений.\nТеперь на ферме {total} растений. 🌸",
    "{user} посадил новые семена 🌾\nЗа сутки выросло +{delta} пшеницы!\nТеперь на ферме {total} растений.",
    "Пчёлы 🐝 решили помочь фермеру {user} с опылением. \nУрожай вырос на +{delta} растений!\nТеперь на ферме {total} растений. 🌼",
    "Фермер {user} поймал вдохновение ✨\nИ целый день сажал арбузы 🍉.\nУрожай вырос на +{delta} растений!\nТеперь на ферме {total} растений.",
    # 10/16/2025
    "🌹 {user} сказал грядке пару ласковых слов 💋\nРастения растаяли от внимания и выросли на +{delta}! 😌\nТеперь на ферме {total} растений.",
    "🌻 Соседка похвалила грядки фермера {user}!\nРастения от радости подпрыгнули и выросли на +{delta}! 🌱💚\nТеперь на ферме {total} растений. 🎉",
    "🎵🐸 На ферме {user} прошёл концерт лягушек!\nПод весёлые кваки урожай вырос на +{delta}! 🌿🎶\nТеперь на ферме {total} растений!",
    "🍀 Удача улыбнулась фермеру {user}!\nОдин кустик внезапно разделился на {delta} новых 🌱✨\nТеперь на ферме {total} растений!",
    "🎧 {user} включил растениям мотивационные подкасты!\nУрожай вдохновился и вырос на +{delta}! 🚀💪\nТеперь на ферме {total} растений.",
    "💃 На рассвете {user} станцевал танец фермера 🌅\nЗемля оценила старания — +{delta} растений! 🌾💫\nТеперь на ферме {total} растений.",
    "☀️ Сегодня солнце особенно улыбнулось ферме {user}!\nРастения решили подрасти на +{delta}! 🌞🌱\nТеперь на ферме {total} растений. 🌿",
    "☕ Фермер {user} пролил кофе на грядку — и не зря!\nРастения проснулись и выросли на +{delta}! ⚡🌾\nТеперь на ферме {total} растений. 💚",
    "🌈 Над фермой {user} появилась радуга!\nПрирост урожая составил +{delta}! 💐✨\nТеперь их {total}! 🌻",
    "🥚 Курица фермера {user} снесла золотое яйцо!\nИ рядом чудом выросло +{delta} растений! 🌟🐔\nТеперь их {total}! 🌿",
    "👽 На поле {user} приземлился инопланетянин!\nОн подарил суперудобрение — урожай вырос на +{delta}! 🚀🌱\nТеперь на ферме {total} растений! 🌌"
]

negative_events = [
    "Ой-ой! Фермера {user} атаковала саранча 🦗.\n-{delta} растений погрызено!\nТеперь на ферме {total} растений.🌱",
    "Зайчик 🐇 побывал на ферме {user}\nИ полакомился {delta} растениями. 🥕\nТеперь на ферме {total} растений.",
    "Гроза 🌩️ обрушилась на грядку фермера {user}.\nДождём вымыто -{delta} растений.\nТеперь на ферме {total} растений.",
    "Соседский козёл 🐐 забежал на ферму {user}\nИ съел -{delta} растений.\nТеперь на ферме {total} растений.",
    "{user} забыл закрыть теплицу ❄️.\nНа улице похолодало и урожай пострадал на -{delta} растений.\nОсталось {total} растений.",
    "У фермера {user} завелись жуки-долгоносики 🪲.\nФерма потеряла -{delta} растений.\nТеперь на ферме {total} растений.",
    "{user} нечаянно пролил солёную воду 🧂.\nУрожай уменьшился на -{delta} растений.\nТеперь на ферме {total} растений.",
    "🐈Кот фермера {user} зарывался в грядку и случайно выкопал -{delta} растений.\nТеперь на ферме {total} растений. 🌿",
    # 10/16/2025
    "🤢 Осёл фермера {user} что-то не то съел...\nОн начал рыгать химическими веществами 💨⚗️\nИ спалил -{delta} растений! 🌾🔥\nТеперь на ферме {total} растений.",
    "🐔 Куры фермера {user} устроили вечеринку!\nЗатоптали -{delta} растений... 😩🌾\nТеперь на ферме {total} растений.",
    "🤦‍♂️ Сосед фермера {user} решил помочь вырастить растения...\nНо перепутал семена с кормом для рыб 🐠💦\n -{delta} растений завяло! Теперь на ферме {total} растений.",
    "🌪️ Пыльный смерч пронёсся над фермой {user}!\nОн унёс -{delta} растений... 💨😭\nТеперь на ферме {total} растений.",
    "☀️ Солнце палило слишком сильно!\nУ фермера {user} подсохло -{delta} растений. 🥵🌿\nТеперь на ферме {total} растений.",
    "🦦 Крот подкопался под грядку {user}!\nИсчезло -{delta} растений 😢\nТеперь на ферме {total} растений.",
    "📺 {user} увлёкся сериалом и забыл про полив 😅\nПока смотрел, растения завяли на -{delta}. 🌱💧\nТеперь на ферме {total} растений."
]

neutral_events = [
    "Это надо же!😳\nСтадо уток пролетело над грядкой фермера {user}.🦆\nНо к сожалению, ничего не выросло.\nКоличество растений на ферме - {total}🌿",
    "{user} посадил фасоль, но вырос один гигантский боб 🌱! Урожай увеличился на +{delta} растений!\nТеперь на ферме {total} растений.",
    "{user} обнаружил картофелину в форме сердца ❤️. Счёт увеличился на +{delta}!\nТеперь на ферме {total} растений. 🥔",
    "У {user} вырос странный огурец длиной в метр 🥒. Урожай увеличился на +{delta}!\nТеперь на ферме {total} растений.",
    "{user} весь день гонял воробьёв 🐦, но растений столько же, сколько было — {total}.",
    # 10/16/2025
    "🐱 Кот Матроскин и корова остались ночевать в ангаре 🐄\nМатроскин попробовал её свежее молоко и сказал: «Ммм😏!» 🥛😺\nНа ферме {user} всё спокойно — {total} растений.",
    "🌹 {user} сказал грядке пару ласковых слов 💋\nРастения растаяли от внимания и выросли на +{delta}! 😌\nТеперь на ферме {total} растений.",
    "🗣️ Фермер {user} весь день разговаривал с растениями 🌿💬\nОни выслушали, но не выросли 😅\nТеперь на ферме {total} растений.",
    "📸 На ферму {user} пришёл турист с фотоаппаратом!\nСделал сотню снимков, но урожай не изменился 🤷‍♂️\nТеперь на ферме {total} растений.",
    "🐈 Кот фермера {user} всю ночь охранял грядки!\nНичего не случилось, но он заслужил миску молока 🥛😺\nТеперь на ферме {total} растений.",
    "🍕 Ветер принёс запах соседней пиццы!\nРастения слегка заволновались, но не выросли 😂🌱\nТеперь на ферме {total} растений.",
    "☄️ На ферме {user} упал метеорит!\nК счастью, прямо в пустое место 🌌\nУрожай цел, как и было — {total}! 🌿",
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
        await message.reply(f"⏳ Упс! На вашей ферме закончилась вода!\nСледующая поставка через {hours}ч {minutes}м. 🚜")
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
            "Это круто, но Я работаю только в группах. 🌱\n"
            "Добавьте меня в желаемую группу,\n"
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
            "Это круто, но Я работаю только в группах. 🌱\n"
            "Добавьте меня в желаемую группу,\n"
            "Прежде чем вы начнёте строить свою ферму! 🚜✨",
            reply_markup=kb.as_markup()
        )
    else:
        await message.reply( # Это текст, который отвечает бот в группах
            "Хэй Йоу! 🧑‍🌾 \n🌱Вот список доступных команд:"
            "\n"
            "\n/farm - Вырастить/Выкопать растение на ферме."
            "\n/balance - Узнать личное количество растений на ферме."
            "\n/top - Список лучших фермеров в группе."
            "\n/global_top - Глобальный список самых лучших фермеров в мире."
            "\n/promo - Использовать секретный промокод\n(Можно найти в нашем канале)"
            "\n\n🗝️ В РАЗРАБОТКЕ:"
            "\n/duel - Бросить азартный вызов другому фермеру."
            "\n/sell - Продать урожай и заработать деньги."
            "\n/shop - Приобрести *плюшки* в магазине."
            "\n/rebirth - Выкопать все грядки и начать выращивать ферму заново, получив награду."
            "\n"
            "\nНаш канал с обновлениями и промокодами: @plantworld_news"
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

    text = "🏆 Топ фермеров группы:\n\n"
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
    text = "🏆 Глобальный топ самых лучших фермеров мира:\n\n"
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
        await message.reply("⚠️ Используйте: /promo <код>")
        return

    group_id = message.chat.id
    user_id = message.from_user.id
    code = command.args.strip()

    if code not in promo_codes:
        await message.reply("❌ Неверный или несуществующий промокод.")
        return

    promo = promo_codes[code]
    if user_id in promo["used_by"]:
        await message.reply("⚠️ Вы уже использовали этот промокод!")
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
        f"🎉 Поздравляем, {message.from_user.first_name}!\n"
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
    text = "🏆 Топ фермеров группы:\n\n"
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
        await message.reply("У вас пока нет растений. Используйте /farm чтобы начать.")
        return

    gardens = farm_data[group_id][user_id].get("gardens", 0)
    await message.reply(f"🌿 Растений на вашей ферме: {gardens}.\nИспользуйте /farm, чтобы вырастить больше! 🚜")


# Не чіпаєм, це шоб бот норм працював
async def main():
    await dp.start_polling(bot)
if __name__ == "__main__":

    asyncio.run(main())



