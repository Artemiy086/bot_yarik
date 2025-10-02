import os
import traceback
from datetime import datetime
from typing import Optional, Dict, Any, Callable
from functools import wraps
from aiogram import Bot
from aiogram.types import Message, CallbackQuery
from utils.logger import setup_logger, log_error, log_database_operation

logger = setup_logger("error_handler")

class ErrorHandler:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.group_id = os.getenv("GROUP_ID")
        self.error_count = 0
        self.last_error_time = None
        
    async def send_error_to_group(self, error: Exception, context: str = "", 
                                 user_id: Optional[int] = None, 
                                 user_data: Optional[Dict[str, Any]] = None,
                                 message: Optional[Message] = None,
                                 callback: Optional[CallbackQuery] = None):
        """
        Отправляет информацию об ошибке в группу администраторов
        """
        if not self.group_id:
            logger.warning("GROUP_ID не установлен - ошибка не будет отправлена в группу")
            return
            
        try:
            # Ограничиваем частоту отправки ошибок (не более 1 в минуту)
            current_time = datetime.now()
            if (self.last_error_time and 
                (current_time - self.last_error_time).seconds < 60):
                self.error_count += 1
                if self.error_count > 5:  # Максимум 5 ошибок в минуту
                    logger.warning("Слишком много ошибок, пропускаем отправку в группу")
                    return
            else:
                self.error_count = 1
                self.last_error_time = current_time
            
            # Формируем сообщение об ошибке
            error_message = self._format_error_message(error, context, user_id, user_data, message, callback)
            
            # Отправляем в группу
            await self.bot.send_message(
                chat_id=self.group_id,
                text=error_message,
                parse_mode="Markdown"
            )
            
            logger.info(f"Ошибка отправлена в группу {self.group_id}")
            
        except Exception as e:
            logger.error(f"Ошибка при отправке ошибки в группу: {e}")
    
    def _format_error_message(self, error: Exception, context: str = "", 
                             user_id: Optional[int] = None,
                             user_data: Optional[Dict[str, Any]] = None,
                             message: Optional[Message] = None,
                             callback: Optional[CallbackQuery] = None) -> str:
        """
        Форматирует сообщение об ошибке для отправки в группу
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Основная информация об ошибке
        error_text = f"🚨 **ОШИБКА БОТА**\n\n"
        error_text += f"⏰ **Время:** {timestamp}\n"
        error_text += f"🔧 **Контекст:** {context}\n"
        error_text += f"❌ **Ошибка:** `{type(error).__name__}: {str(error)}`\n"
        
        # Информация о пользователе
        if user_id:
            error_text += f"👤 **Пользователь:** {user_id}\n"
        
        # Информация о сообщении
        if message:
            error_text += f"💬 **Тип:** Сообщение\n"
            error_text += f"📝 **Текст:** `{message.text[:100]}{'...' if len(message.text) > 100 else ''}`\n"
            if message.from_user:
                error_text += f"👤 **От:** {message.from_user.first_name}"
                if message.from_user.username:
                    error_text += f" (@{message.from_user.username})"
                error_text += f" (ID: {message.from_user.id})\n"
        
        # Информация о callback
        if callback:
            error_text += f"🔘 **Тип:** Callback\n"
            error_text += f"📝 **Данные:** `{callback.data}`\n"
            if callback.from_user:
                error_text += f"👤 **От:** {callback.from_user.first_name}"
                if callback.from_user.username:
                    error_text += f" (@{callback.from_user.username})"
                error_text += f" (ID: {callback.from_user.id})\n"
        
        # Дополнительные данные пользователя
        if user_data:
            error_text += f"📊 **Данные пользователя:** `{user_data}`\n"
        
        # Stack trace (первые 10 строк)
        stack_trace = traceback.format_exc()
        if stack_trace:
            stack_lines = stack_trace.split('\n')[:10]
            error_text += f"\n🔍 **Stack trace:**\n```\n{chr(10).join(stack_lines)}\n```"
        
        # Добавляем счетчик ошибок
        if self.error_count > 1:
            error_text += f"\n⚠️ **Всего ошибок за последнюю минуту:** {self.error_count}"
        
        return error_text
    
    async def handle_error(self, error: Exception, context: str = "", 
                          user_id: Optional[int] = None,
                          user_data: Optional[Dict[str, Any]] = None,
                          message: Optional[Message] = None,
                          callback: Optional[CallbackQuery] = None):
        """
        Обрабатывает ошибку: логирует и отправляет в группу
        """
        # Логируем ошибку
        logger.error(f"ERROR in {context} (User: {user_id}): {str(error)}", exc_info=True)
        
        # Отправляем в группу
        await self.send_error_to_group(error, context, user_id, user_data, message, callback)

# Глобальный экземпляр обработчика ошибок
error_handler = None

def init_error_handler(bot: Bot):
    """Инициализирует глобальный обработчик ошибок"""
    global error_handler
    error_handler = ErrorHandler(bot)
    return error_handler

def get_error_handler() -> Optional[ErrorHandler]:
    """Возвращает глобальный обработчик ошибок"""
    return error_handler

def handle_errors(context: str = ""):
    """
    Декоратор для автоматической обработки ошибок в обработчиках
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                # Извлекаем информацию о пользователе и сообщении
                user_id = None
                message = None
                callback = None
                
                # Ищем объекты Message и CallbackQuery в аргументах
                for arg in args:
                    if isinstance(arg, Message):
                        message = arg
                        user_id = arg.from_user.id if arg.from_user else None
                        break
                    elif isinstance(arg, CallbackQuery):
                        callback = arg
                        user_id = arg.from_user.id if arg.from_user else None
                        break
                
                # Также проверяем kwargs
                for key, value in kwargs.items():
                    if isinstance(value, Message):
                        message = value
                        user_id = value.from_user.id if value.from_user else None
                        break
                    elif isinstance(value, CallbackQuery):
                        callback = value
                        user_id = value.from_user.id if value.from_user else None
                        break
                
                # Обрабатываем ошибку
                handler = get_error_handler()
                if handler:
                    await handler.handle_error(
                        error=e,
                        context=context or func.__name__,
                        user_id=user_id,
                        message=message,
                        callback=callback
                    )
                
                # Отправляем сообщение пользователю об ошибке
                if message:
                    try:
                        await message.answer("⚠️ Произошла ошибка. Попробуйте позже или обратитесь к администратору.")
                    except:
                        pass
                elif callback:
                    try:
                        await callback.answer("⚠️ Произошла ошибка", show_alert=True)
                    except:
                        pass
                
                # Пробрасываем ошибку дальше
                raise
                
        return wrapper
    return decorator
