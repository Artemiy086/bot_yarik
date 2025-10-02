import re
import phonenumbers
from typing import Tuple, Optional
from datetime import datetime, timedelta


# Функции валидации регистрации удалены - регистрация больше не нужна


def validate_price(price: str) -> Tuple[bool, str]:
    """
    Валидация цены заказа
    """
    if not price or not price.strip():
        return False, "Цена не может быть пустой"
    
    price = price.strip()
    
    # Проверка на числовое значение
    try:
        price_value = float(price)
        if price_value <= 0:
            return False, "Цена должна быть больше 0"
        if price_value > 1000000:
            return False, "Цена слишком высокая (макс. 1,000,000)"
        return True, ""
    except ValueError:
        return False, "Цена должна быть числом"


def validate_deadline(deadline: str) -> Tuple[bool, str]:
    """
    Валидация срока выполнения
    """
    if not deadline or not deadline.strip():
        return False, "Срок выполнения не может быть пустым"
    
    deadline = deadline.strip()
    
    if len(deadline) < 3:
        return False, "Срок выполнения слишком короткий"
    
    if len(deadline) > 100:
        return False, "Срок выполнения слишком длинный (макс. 100 символов)"
    
    return True, ""


def validate_service(service: str) -> Tuple[bool, str]:
    """
    Валидация названия сервиса
    """
    if not service or not service.strip():
        return False, "Название сервиса не может быть пустым"
    
    service = service.strip()
    
    if len(service) < 3:
        return False, "Название сервиса слишком короткое (мин. 3 символа)"
    
    if len(service) > 200:
        return False, "Название сервиса слишком длинное (макс. 200 символов)"
    
    return True, ""


def validate_user_id(user_id_str: str) -> Tuple[bool, str, Optional[int]]:
    """
    Валидация ID пользователя
    """
    if not user_id_str or not user_id_str.strip():
        return False, "ID пользователя не может быть пустым", None
    
    try:
        user_id = int(user_id_str.strip())
        if user_id <= 0:
            return False, "ID пользователя должен быть положительным числом", None
        return True, "", user_id
    except ValueError:
        return False, "ID пользователя должен быть числом", None


def validate_message_text(text: str) -> Tuple[bool, str]:
    """
    Валидация текста сообщения
    """
    if not text or not text.strip():
        return False, "Текст сообщения не может быть пустым"
    
    text = text.strip()
    
    if len(text) < 1:
        return False, "Текст сообщения слишком короткий"
    
    if len(text) > 4000:
        return False, "Текст сообщения слишком длинный (макс. 4000 символов)"
    
    return True, ""


def validate_file_extension(filename: str, allowed_extensions: list = None) -> Tuple[bool, str]:
    """
    Валидация расширения файла
    """
    if not filename:
        return False, "Имя файла не может быть пустым"
    
    if allowed_extensions is None:
        allowed_extensions = ['.txt']
    
    file_extension = filename.lower()
    for ext in allowed_extensions:
        if file_extension.endswith(ext.lower()):
            return True, ""
    
    return False, f"Разрешены только файлы: {', '.join(allowed_extensions)}"


def validate_cancel_command(text: str) -> bool:
    """
    Проверка команды отмены
    """
    return text.strip() == "0" 