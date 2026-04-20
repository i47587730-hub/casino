import asyncio
import logging
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import LabeledPrice, PreCheckoutQuery
from config import BOT_TOKEN

# Включаем логирование, чтобы видеть ошибки в консоли
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Объект бота и диспетчер
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Временное хранилище для баланса пользователей
user_balances = {}

# --- КЛАВИАТУРЫ ---

def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🎮 Все игры (15+)", callback_data="games_menu"))
    builder.row(types.InlineKeyboardButton(text="💰 Баланс", callback_data="check_balance"))
    builder.row(types.InlineKeyboardButton(text="⭐ Купить звезды", callback_data="buy_stars"))
    return builder.as_markup()

def get_games_keyboard():
    builder = InlineKeyboardBuilder()
    # Список игр
    games = [
        ("🎰 Слоты", "game_slots"), ("🎲 Кубик", "game_dice"), ("🎯 Дартс", "game_darts"),
        ("🏀 Баскет", "game_basket"), ("⚽ Футбол", "game_football"), ("🎳 Боулинг", "game_bowling"),
        ("🪙 Монетка", "game_coin"), ("🔢 Число", "game_guess"), ("✊ КНБ", "game_rsp"),
        ("💣 Минер", "game_mines"), ("🃏 Блэкджек", "game_bj"), ("🔮 Шар", "game_magic"),
        ("🐎 Скачки", "game_race"), ("📦 Коробка", "game_box"), ("🎟 Лотерея", "game_lotto")
    ]
    for text, callback in games:
        builder.add(types.InlineKeyboardButton(text=text, callback_data=callback))
    builder.adjust(2)
    builder.row(types.InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main"))
    return builder.as_markup()

# --- ОБРАБОТЧИКИ ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_balances:
        user_balances[user_id] = 100
    print(f"DEBUG: Пользователь {user_id} нажал /start. Баланс: {user_balances[user_id]}")
    await message.answer(
        f"Привет! У тебя есть {user_balances[user_id]} звезд.\nВыбирай раздел:",
        reply_markup=get_main_keyboard()
    )

@dp.callback_query(F.data == "games_menu")
async def games_menu(callback: types.CallbackQuery):
    print("DEBUG: Нажата кнопка 'Все игры'")
    await callback.answer()
    await callback.message.edit_text("Выберите игру (стоимость — 10 звезд):", reply_markup=get_games_keyboard())

@dp.callback_query(F.data == "check_balance")
async def check_balance(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    balance = user_balances.get(user_id, 100)
    print(f"DEBUG: Проверка баланса для {user_id}: {balance}")
    await callback.answer(f"Твой баланс: {balance} звезд", show_alert=True)

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery):
    await callback.answer()
    user_id = callback.from_user.id
    balance = user_balances.get(user_id, 100)
    await callback.message.edit_text(
        f"У тебя есть {balance} звезд.\nВыбирай раздел:",
        reply_markup=get_main_keyboard()
    )

# --- ЛОГИКА ИГР (УПРОЩЕННЫЙ ОБРАБОТЧИК) ---

@dp.callback_query(F.data.startswith("game_"))
async def play_game(callback: types.CallbackQuery):
    game = callback.data.split("_")[1]
    user_id = callback.from_user.id
    print(f"DEBUG: Попытка запустить игру: {game} пользователем {user_id}")
    
    # Сначала отвечаем на колбэк, чтобы кнопка не висела
    await callback.answer(f"Запуск {game}...")

    # Проверка баланса
    current_balance = user_balances.get(user_id, 100)
    if current_balance < 10:
        await callback.message.answer("❌ Недостаточно звезд! Пополни баланс.")
        return

    # Списываем 10 звезд
    user_balances[user_id] = current_balance - 10
    print(f"DEBUG: Списано 10 звезд. Остаток: {user_balances[user_id]}")

    # Логика игр
    dice_emojis = {"slots": "🎰", "dice": "🎲", "darts": "🎯", "basket": "🏀", "football": "⚽", "bowling": "🎳"}
    
    if game in dice_emojis:
        msg = await callback.message.answer_dice(emoji=dice_emojis[game])
        val = msg.dice.value
        await asyncio.sleep(4)
        win = False
        if game == "slots" and val in [1, 22, 43, 64]: win = True; win_amt = 100
        elif game == "dice" and val >= 4: win = True; win_amt = 20
        elif game == "darts" and val >= 5: win = True; win_amt = 30
        elif game == "basket" and val >= 4: win = True; win_amt = 25
        elif game == "football" and val >= 3: win = True; win_amt = 20
        elif game == "bowling" and val >= 5: win = True; win_amt = 40
        
        if win:
            user_balances[user_id] += win_amt
            await callback.message.answer(f"🎉 Победа! +{win_amt} звезд!")
        else:
            await callback.message.answer("Увы, проигрыш.")
            
    elif game == "coin":
        if random.choice([True, False]):
            user_balances[user_id] += 20
            await callback.message.answer("🪙 Орел! +20 звезд!")
        else:
            await callback.message.answer("🪙 Решка. Проигрыш.")
    
    elif game == "guess":
        if random.randint(1, 3) == random.randint(1, 3):
            user_balances[user_id] += 30
            await callback.message.answer("🔢 Угадал! +30 звезд!")
        else:
            await callback.message.answer("🔢 Не угадал.")

    elif game == "rsp":
        if random.random() > 0.5:
            user_balances[user_id] += 25
            await callback.message.answer("✊ Ты победил! +25 звезд!")
        else:
            await callback.message.answer("✋ Я победил!")

    elif game == "mines":
        if random.random() > 0.5:
            user_balances[user_id] += 40
            await callback.message.answer("💣 Прошел! +40 звезд!")
        else:
            await callback.message.answer("💣 Взрыв!")

    elif game == "bj":
        if random.randint(1, 10) > 5:
            user_balances[user_id] += 30
            await callback.message.answer("🃏 Выиграл! +30 звезд!")
        else:
            await callback.message.answer("🃏 Проиграл!")

    elif game == "magic":
        user_balances[user_id] += 15
        await callback.message.answer("🔮 Шар удачи! +15 звезд!")

    elif game == "race":
        if random.randint(1, 4) == 1:
            user_balances[user_id] += 50
            await callback.message.answer("🐎 Первая! +50 звезд!")
        else:
            await callback.message.answer("🐎 Последняя.")

    elif game == "box":
        p = random.choice([0, 20, 50])
        user_balances[user_id] += p
        await callback.message.answer(f"📦 В коробке: {p} звезд!")

    elif game == "lotto":
        if random.randint(1, 5) == 1:
            user_balances[user_id] += 100
            await callback.message.answer("🎟 Выигрыш! +100 звезд!")
        else:
            await callback.message.answer("🎟 Пусто.")

    await callback.message.answer(f"Баланс: {user_balances[user_id]} звезд.", reply_markup=get_main_keyboard())

# --- ПОКУПКА ---

@dp.callback_query(F.data == "buy_stars")
async def buy_stars_menu(callback: types.CallbackQuery):
    await callback.answer()
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="⭐ 50 за 5 XTR", callback_data="buy_50"))
    builder.row(types.InlineKeyboardButton(text="⭐ 200 за 20 XTR", callback_data="buy_200"))
    builder.row(types.InlineKeyboardButton(text="⭐ 500 за 50 XTR", callback_data="buy_500"))
    builder.row(types.InlineKeyboardButton(text="⭐ 1000 за 100 XTR", callback_data="buy_1000"))
    builder.row(types.InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main"))
    await callback.message.edit_text("Выберите пакет:", reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("buy_"))
async def send_invoice(callback: types.CallbackQuery):
    amt = callback.data.split("_")[1]
    prices_map = {"50": 5, "200": 20, "500": 50, "1000": 100}
    xtr = prices_map.get(amt)
    await bot.send_invoice(
        chat_id=callback.message.chat.id,
        title=f"{amt} звезд",
        description=f"Пополнение на {amt}",
        payload=f"stars_{amt}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="Звезды", amount=xtr)]
    )
    await callback.answer()

@dp.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: types.Message):
    amt = int(message.successful_payment.invoice_payload.split("_")[1])
    user_id = message.from_user.id
    user_balances[user_id] = user_balances.get(user_id, 100) + amt
    await message.answer(f"✅ +{amt} звезд! Баланс: {user_balances[user_id]}", reply_markup=get_main_keyboard())

async def main():
    print("--- БОТ ЗАПУЩЕН И ГОТОВ К РАБОТЕ ---")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())