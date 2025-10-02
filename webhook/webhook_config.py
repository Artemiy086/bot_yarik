"""
Конфигурация для webhook режима бота
"""
import os
from dotenv import load_dotenv

# Загрузка переменных окружения
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
    print(f"WebhookConfig: переменные окружения загружены из {dotenv_path}")
else:
    print(f"WebhookConfig: файл .env не найден по пути {dotenv_path}")

class WebhookConfig:
    """Класс конфигурации webhook"""
    
    # Основные настройки бота
    BOT_TOKEN = os.getenv("BOT_TOKEN")
    
    # Webhook настройки
    WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "localhost")
    WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8443"))
    WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
    WEBHOOK_URL = f"https://{WEBHOOK_HOST}:{WEBHOOK_PORT}{WEBHOOK_PATH}"
    
    # SSL сертификаты (для продакшена)
    WEBHOOK_SSL_CERT = os.getenv("WEBHOOK_SSL_CERT", "")
    WEBHOOK_SSL_PRIV = os.getenv("WEBHOOK_SSL_PRIV", "")
    
    # Настройки базы данных
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_DATABASE = os.getenv("DB_DATABASE")
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT")
    
    # Дополнительные настройки
    DROP_PENDING_UPDATES = os.getenv("DROP_PENDING_UPDATES", "true").lower() == "true"
    SECRET_TOKEN = os.getenv("WEBHOOK_SECRET_TOKEN", "")
    
    @classmethod
    def validate(cls):
        """Проверка обязательных переменных окружения"""
        required_vars = [
            "BOT_TOKEN", "DB_USER", "DB_PASSWORD", 
            "DB_DATABASE", "DB_HOST", "DB_PORT"
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(cls, var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Отсутствуют обязательные переменные окружения: {missing_vars}")
        
        # Валидация secret token
        if cls.SECRET_TOKEN:
            import re
            if not re.match(r'^[a-zA-Z0-9_-]+$', cls.SECRET_TOKEN):
                raise ValueError("WEBHOOK_SECRET_TOKEN содержит недопустимые символы. Используйте только буквы, цифры, дефисы и подчеркивания")
        
        return True
    
    @classmethod
    def get_webhook_url(cls):
        """Получение URL для webhook"""
        return cls.WEBHOOK_URL
    
    @classmethod
    def has_ssl_certificates(cls):
        """Проверка наличия SSL сертификатов"""
        return bool(cls.WEBHOOK_SSL_CERT and cls.WEBHOOK_SSL_PRIV)
    
    @classmethod
    def get_ssl_context_config(cls):
        """Получение конфигурации SSL"""
        if cls.has_ssl_certificates():
            return {
                "cert_file": cls.WEBHOOK_SSL_CERT,
                "key_file": cls.WEBHOOK_SSL_PRIV
            }
        return None
