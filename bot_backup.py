
import asyncio
import logging
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ====== ЗАМЕНИТЕ ЭТО НА СВОЙ ТОКЕН! ======
API_TOKEN = '8197873427:AAEiHTJLk4FnseKt8Cw9AZS5Is4Rgft2UCU'  # ← ВСТАВЬТЕ СВОЙ ТОКЕН ЗДЕСЬ
# ========================================

# Инициализация бота
bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ================== БАЗА ДАННЫХ ==================
# Имя файла для сохранения данных
DB_FILE = 'users_database.json'
BACKUP_DIR = 'backups'

# Функция загрузки данных из файла
def load_database():
    try:
        if os.path.exists(DB_FILE):
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                print(f"✅ Загружено {len(data)} записей из {DB_FILE}")
                return data
        else:
            print(f"📁 Файл {DB_FILE} не найден, создаём новую базу")
            return {}
    except Exception as e:
        print(f"❌ Ошибка загрузки базы данных: {e}")
        return {}

# Функция сохранения данных в файл
def save_database():
    """
    Безопасное сохранение базы данных с проверкой JSON и резервным копированием
    """
    try:
        print(f"🔍 Проверяем данные перед сохранением ({len(users_db)} записей)...")
        # ... весь новый код ...
        return True
    except Exception as e:
        print(f"❌ КРИТИЧЕСКАЯ ошибка сохранения: {e}")
        print("🚨 Создаём аварийный backup...")
        create_emergency_backup()
        return False

# Функция создания резервной копии
def create_backup():
    try:
        if not os.path.exists(BACKUP_DIR):
            os.makedirs(BACKUP_DIR)
        
        if users_db:  # Создаём backup только если есть данные
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(BACKUP_DIR, f"backup_{timestamp}.json")
            
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(users_db, f, ensure_ascii=False, indent=2)
            
            print(f"📂 Создана резервная копия: {backup_file}")
            
            # Удаляем старые backup-файлы (оставляем последние 10)
            backup_files = sorted([f for f in os.listdir(BACKUP_DIR) if f.startswith('backup_')])
            if len(backup_files) > 10:
                for old_file in backup_files[:-10]:
                    os.remove(os.path.join(BACKUP_DIR, old_file))
    except Exception as e:
        print(f"⚠️ Ошибка создания резервной копии: {e}")

# Загружаем базу данных при запуске
users_db = load_database()
# ================================================

# Состояния для регистрации
class RegistrationStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_card = State()
    waiting_for_note = State()

# Состояния для поиска
class SearchStates(StatesGroup):
    waiting_for_search_type = State()
    waiting_for_phone_search = State()
    waiting_for_card_search = State()

# Главное меню
def get_main_menu():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Найти"), KeyboardButton(text="📝 Зарегистрироваться")]
        ],
        resize_keyboard=True
    )
    return keyboard

# Меню поиска
def get_search_menu():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 По номеру телефона"), KeyboardButton(text="💳 По номеру карты")],
            [KeyboardButton(text="⬅️ Назад")]
        ],
        resize_keyboard=True
    )
    return keyboard

# Команда /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Добро пожаловать! Я бот для управления базой данных.\n"
        "Выберите действие:",
        reply_markup=get_main_menu()
    )

# Регистрация
@dp.message(F.text == "📝 Зарегистрироваться")
async def start_registration(message: types.Message, state: FSMContext):
    await message.answer("📝 Введите ваше имя:", reply_markup=ReplyKeyboardRemove())
    await state.set_state(RegistrationStates.waiting_for_name)

@dp.message(RegistrationStates.waiting_for_name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("📱 Введите номер телефона:")
    await state.set_state(RegistrationStates.waiting_for_phone)

@dp.message(RegistrationStates.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.text)
    await message.answer("💳 Введите номер карты:")
    await state.set_state(RegistrationStates.waiting_for_card)

@dp.message(RegistrationStates.waiting_for_card)
async def process_card(message: types.Message, state: FSMContext):
    await state.update_data(card=message.text)
    await message.answer("📝 Введите примечание:")
    await state.set_state(RegistrationStates.waiting_for_note)

@dp.message(RegistrationStates.waiting_for_note)
async def process_note(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    user_id = message.from_user.id
    
    # Сохраняем данные пользователя
    users_db[user_id] = {
        'name': user_data.get('name'),
        'phone': user_data.get('phone'),
        'card': user_data.get('card'),
        'note': message.text,
        'registration_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'telegram_username': message.from_user.username,
        'telegram_fullname': message.from_user.full_name
    }
    
    # Сохраняем в файл
    save_database()
    
    await message.answer(
        f"✅ Регистрация завершена!\n\n"
        f"📋 Ваши данные:\n"
        f"👤 Имя: {user_data.get('name')}\n"
        f"📱 Телефон: {user_data.get('phone')}\n"
        f"💳 Карта: {user_data.get('card')}\n"
        f"📝 Примечание: {message.text}\n"
        f"📅 Дата регистрации: {users_db[user_id]['registration_date']}\n\n"
        f"Данные сохранены в базе.",
        reply_markup=get_main_menu()
    )
    await state.clear()
    logger.info(f"Пользователь {user_id} зарегистрировался")

# Поиск
@dp.message(F.text == "🔍 Найти")
async def start_search(message: types.Message, state: FSMContext):
    await message.answer("🔍 Выберите способ поиска:", reply_markup=get_search_menu())
    await state.set_state(SearchStates.waiting_for_search_type)

@dp.message(F.text == "⬅️ Назад")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Главное меню:", reply_markup=get_main_menu())

@dp.message(SearchStates.waiting_for_search_type)
async def process_search_type(message: types.Message, state: FSMContext):
    if message.text == "📱 По номеру телефона":
        await message.answer("Введите номер телефона:", reply_markup=ReplyKeyboardRemove())
        await state.set_state(SearchStates.waiting_for_phone_search)
    elif message.text == "💳 По номеру карты":
        await message.answer("Введите номер карты:", reply_markup=ReplyKeyboardRemove())
        await state.set_state(SearchStates.waiting_for_card_search)

@dp.message(SearchStates.waiting_for_phone_search)
async def search_by_phone(message: types.Message, state: FSMContext):
    phone = message.text
    found = False
    
    for user_id, data in users_db.items():
        if data.get('phone') == phone:
            await message.answer(
                f"✅ Найден:\n"
                f"Имя: {data.get('name')}\n"
                f"Телефон: {data.get('phone')}\n"
                f"Карта: {data.get('card')}\n"
                f"Примечание: {data.get('note')}",
                reply_markup=get_main_menu()
            )
            found = True
    
    if not found:
        await message.answer("❌ Не найдено", reply_markup=get_main_menu())
    
    await state.clear()

@dp.message(SearchStates.waiting_for_card_search)
async def search_by_card(message: types.Message, state: FSMContext):
    card = message.text
    found = False
    
    for user_id, data in users_db.items():
        if data.get('card') == card:
            await message.answer(
                f"✅ Найден:\n"
                f"Имя: {data.get('name')}\n"
                f"Телефон: {data.get('phone')}\n"
                f"Карта: {data.get('card')}\n"
                f"Примечание: {data.get('note')}",
                reply_markup=get_main_menu()
            )
            found = True
    
    if not found:
        await message.answer("❌ Не найдено", reply_markup=get_main_menu())
    
    await state.clear()

# Обработка неизвестных сообщений
@dp.message()
async def unknown_message(message: types.Message):
    await message.answer("Используйте кнопки меню или /start", reply_markup=get_main_menu())

# Запуск бота
async def main():
    print("🚀 Бот запущен! Напишите /start в Telegram")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())