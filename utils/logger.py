import logging
import os
from datetime import datetime
from typing import Optional


def setup_logger(name: str = "bot_logger", log_level: str = "INFO") -> logging.Logger:
    """
    Настройка логгера с файловым и консольным выводом
    """
    # Создаем папку для логов если её нет
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Настраиваем логгер
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Очищаем существующие обработчики
    logger.handlers.clear()
    
    # Форматтер для логов
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    
    # Консольный обработчик
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Файловый обработчик для всех логов
    file_handler = logging.FileHandler(
        os.path.join(log_dir, f"{datetime.now().strftime('%Y-%m-%d')}.log"),
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Файловый обработчик для ошибок
    error_handler = logging.FileHandler(
        os.path.join(log_dir, f"{datetime.now().strftime('%Y-%m-%d')}_errors.log"),
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)
    
    return logger


def log_user_action(logger: logging.Logger, user_id: int, action: str, details: Optional[str] = None):
    """
    Логирование действий пользователя
    """
    message = f"USER_ACTION - User {user_id}: {action}"
    if details:
        message += f" - {details}"
    logger.info(message)


def log_admin_action(logger: logging.Logger, admin_id: int, action: str, details: Optional[str] = None):
    """
    Логирование действий администратора
    """
    message = f"ADMIN_ACTION - Admin {admin_id}: {action}"
    if details:
        message += f" - {details}"
    logger.info(message)


def log_error(logger: logging.Logger, error: Exception, context: str = "", user_id: Optional[int] = None):
    """
    Логирование ошибок с контекстом
    """
    message = f"ERROR in {context}"
    if user_id:
        message += f" (User: {user_id})"
    message += f": {str(error)}"
    logger.error(message, exc_info=True)
    
    # Отправляем ошибку в группу через обработчик ошибок
    try:
        from utils.error_handler import get_error_handler
        handler = get_error_handler()
        if handler:
            import asyncio
            # Создаем новую задачу для асинхронной отправки
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(handler.handle_error(error, context, user_id))
            else:
                loop.run_until_complete(handler.handle_error(error, context, user_id))
    except Exception as e:
        # Если не удалось отправить в группу, просто логируем
        logger.error(f"Не удалось отправить ошибку в группу: {e}")


def log_database_operation(logger: logging.Logger, operation: str, table: str, details: Optional[str] = None):
    """
    Логирование операций с базой данных
    """
    message = f"DB_OPERATION - {operation} on {table}"
    if details:
        message += f" - {details}"
    logger.info(message)


def log_payment(logger: logging.Logger, user_id: int, amount: float, currency: str, status: str):
    """
    Логирование платежных операций
    """
    message = f"PAYMENT - User {user_id}: {amount} {currency} - {status}"
    logger.info(message)


def log_file_operation(logger: logging.Logger, operation: str, filename: str, success: bool):
    """
    Логирование операций с файлами
    """
    status = "SUCCESS" if success else "FAILED"
    message = f"FILE_OPERATION - {operation} {filename} - {status}"
    logger.info(message) 