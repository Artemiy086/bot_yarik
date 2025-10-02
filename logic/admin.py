from aiogram import types, Router, F
from main import db
from aiogram.filters.command import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from utils.validation import validate_user_id, validate_message_text, validate_file_extension, validate_cancel_command
from utils.logger import setup_logger, log_admin_action, log_error, log_file_operation
import os

logger = setup_logger("admin_module")

admin_router = Router()

class AdminStates(StatesGroup):
    WAITING_SUPPLIERS_FILE = State()

ADMIN_IDS = [1976421608, 5159492829]  # Замените на реальные id админов

# Проверка, что пользователь - админ
async def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

# Просмотр всех пользователей
@admin_router.message(Command("admin_users"))
async def admin_list_users(message: types.Message):
    try:
        admin_id = message.from_user.id
        
        if not await is_admin(admin_id):
            await message.answer("Нет доступа")
            logger.warning(f"Попытка доступа к админ-панели от пользователя {admin_id}")
            return
        
        log_admin_action(logger, admin_id, "list_users")
        
        users = await db.get_all_users()
        if not users:
            await message.answer("Пользователей не найдено")
            log_admin_action(logger, admin_id, "list_users", "no_users_found")
            return
        
        text = "Список пользователей:\n"
        for user in users:
            text += f"ID: {user['id']}, {user['last_name']} {user['first_name']} {user['middle_name']}\n"
        
        await message.answer(text)
        log_admin_action(logger, admin_id, "list_users", f"found_{len(users)}_users")
        
    except Exception as e:
        log_error(logger, e, "admin_list_users", message.from_user.id)
        await message.answer("Произошла ошибка при получении списка пользователей.")

# Смена файла поставщиков
@admin_router.message(Command("admin_set_suppliers"))
async def admin_set_suppliers(message: types.Message, state: FSMContext):
    try:
        admin_id = message.from_user.id
        
        if not await is_admin(admin_id):
            await message.answer("Нет доступа")
            logger.warning(f"Попытка доступа к админ-панели от пользователя {admin_id}")
            return
        
        log_admin_action(logger, admin_id, "set_suppliers_started")
        
        await message.answer("Пришлите новый файл базы поставщиков (txt) или отправьте 0 для отмены")
        await state.set_state(AdminStates.WAITING_SUPPLIERS_FILE)
        
    except Exception as e:
        log_error(logger, e, "admin_set_suppliers", message.from_user.id)
        await message.answer("Произошла ошибка.")

@admin_router.message(AdminStates.WAITING_SUPPLIERS_FILE)
async def process_suppliers_file(message: types.Message, state: FSMContext):
    try:
        admin_id = message.from_user.id
        
        if not await is_admin(admin_id):
            await message.answer("Нет доступа")
            await state.clear()
            logger.warning(f"Попытка доступа к админ-панели от пользователя {admin_id}")
            return
        
        if validate_cancel_command(message.text):
            await state.clear()
            await message.answer("Действие отменено")
            log_admin_action(logger, admin_id, "set_suppliers_cancelled")
            return
        
        if not message.document:
            await message.answer("Неверный ввод данных. Отправьте файл .txt или 0 для отмены")
            log_admin_action(logger, admin_id, "set_suppliers_error", "no_document")
            return
        
        is_valid, error_msg = validate_file_extension(message.document.file_name, ['.txt'])
        if not is_valid:
            await message.answer(error_msg)
            log_admin_action(logger, admin_id, "set_suppliers_error", f"invalid_extension: {message.document.file_name}")
            return
        
        try:
            # Скачиваем файл
            file_info = await message.bot.get_file(message.document.file_id)
            downloaded_file = await message.bot.download_file(file_info.file_path)
            
            # Сохраняем как database_postavki.txt
            file_path = "db/database_postavki.txt"
            with open(file_path, 'wb') as new_file:
                new_file.write(downloaded_file.read())
            
            await message.answer("✅ Файл базы поставщиков успешно обновлен!")
            await state.clear()
            
            log_file_operation(logger, "update_suppliers", file_path, True)
            log_admin_action(logger, admin_id, "set_suppliers_success", f"file: {message.document.file_name}")
            
        except Exception as e:
            log_error(logger, e, "process_suppliers_file_download", admin_id)
            await message.answer(f"❌ Ошибка при обновлении файла: {str(e)}")
            await state.clear()
            
    except Exception as e:
        log_error(logger, e, "process_suppliers_file", message.from_user.id)
        await message.answer("Произошла ошибка при обработке файла.")
        await state.clear()

# Отправка сообщения пользователю по id
@admin_router.message(Command("admin_msg"))
async def admin_msg_user(message: types.Message):
    try:
        admin_id = message.from_user.id
        
        if not await is_admin(admin_id):
            await message.answer("Нет доступа")
            logger.warning(f"Попытка доступа к админ-панели от пользователя {admin_id}")
            return
        
        args = message.text.split()
        if len(args) < 3:
            await message.answer("Использование: /admin_msg <user_id> <текст>")
            log_admin_action(logger, admin_id, "admin_msg_error", "invalid_usage")
            return
        
        # Валидация user_id
        is_valid_user_id, error_msg_user_id, user_id = validate_user_id(args[1])
        if not is_valid_user_id:
            await message.answer(f"Ошибка в ID пользователя: {error_msg_user_id}")
            log_admin_action(logger, admin_id, "admin_msg_error", f"invalid_user_id: {args[1]}")
            return
        
        # Валидация текста сообщения
        message_text = " ".join(args[2:])
        is_valid_text, error_msg_text = validate_message_text(message_text)
        if not is_valid_text:
            await message.answer(f"Ошибка в тексте сообщения: {error_msg_text}")
            log_admin_action(logger, admin_id, "admin_msg_error", f"invalid_text: {error_msg_text}")
            return
        
        try:
            await message.bot.send_message(user_id, f"Сообщение от администратора:\n{message_text}")
            await message.answer("Сообщение отправлено")
            
            log_admin_action(logger, admin_id, "admin_msg_sent", f"to_user: {user_id}")
            
        except Exception as e:
            log_error(logger, e, "admin_msg_send", admin_id)
            await message.answer(f"Ошибка отправки: {e}")
            
    except Exception as e:
        log_error(logger, e, "admin_msg_user", message.from_user.id)
        await message.answer("Произошла ошибка при отправке сообщения.")
