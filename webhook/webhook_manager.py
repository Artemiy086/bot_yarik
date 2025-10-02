#!/usr/bin/env python3
"""
Скрипт для управления webhook
"""
import asyncio
import aiohttp
import argparse
from webhook_config import WebhookConfig
from utils.logger import setup_logger

logger = setup_logger("webhook_manager")

class WebhookManager:
    """Класс для управления webhook"""
    
    def __init__(self):
        self.bot_token = WebhookConfig.BOT_TOKEN
        self.webhook_url = WebhookConfig.get_webhook_url()
        self.secret_token = WebhookConfig.SECRET_TOKEN
    
    async def set_webhook(self):
        """Установка webhook"""
        try:
            logger.info(f"Установка webhook на {self.webhook_url}")
            
            params = {
                "url": self.webhook_url,
                "drop_pending_updates": WebhookConfig.DROP_PENDING_UPDATES
            }
            
            if self.secret_token:
                params["secret_token"] = self.secret_token
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"https://api.telegram.org/bot{self.bot_token}/setWebhook",
                    json=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("ok"):
                            logger.info("Webhook успешно установлен")
                            return True
                        else:
                            logger.error(f"Ошибка установки webhook: {data.get('description')}")
                            return False
                    else:
                        logger.error(f"HTTP ошибка: {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"Ошибка установки webhook: {e}")
            return False
    
    async def delete_webhook(self):
        """Удаление webhook"""
        try:
            logger.info("Удаление webhook...")
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"https://api.telegram.org/bot{self.bot_token}/deleteWebhook"
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("ok"):
                            logger.info("Webhook успешно удален")
                            return True
                        else:
                            logger.error(f"Ошибка удаления webhook: {data.get('description')}")
                            return False
                    else:
                        logger.error(f"HTTP ошибка: {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"Ошибка удаления webhook: {e}")
            return False
    
    async def get_webhook_info(self):
        """Получение информации о webhook"""
        try:
            logger.info("Получение информации о webhook...")
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"https://api.telegram.org/bot{self.bot_token}/getWebhookInfo"
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("ok"):
                            webhook_info = data.get("result", {})
                            
                            logger.info("=== Информация о webhook ===")
                            logger.info(f"URL: {webhook_info.get('url', 'Не установлен')}")
                            logger.info(f"Pending updates: {webhook_info.get('pending_update_count', 0)}")
                            logger.info(f"Last error date: {webhook_info.get('last_error_date')}")
                            logger.info(f"Last error message: {webhook_info.get('last_error_message', 'Нет ошибок')}")
                            logger.info(f"Max connections: {webhook_info.get('max_connections', 'Не ограничено')}")
                            logger.info(f"Allowed updates: {webhook_info.get('allowed_updates', [])}")
                            
                            return webhook_info
                        else:
                            logger.error(f"Ошибка получения информации: {data.get('description')}")
                            return None
                    else:
                        logger.error(f"HTTP ошибка: {response.status}")
                        return None
                        
        except Exception as e:
            logger.error(f"Ошибка получения информации о webhook: {e}")
            return None
    
    async def test_webhook(self):
        """Тестирование webhook"""
        try:
            logger.info("Тестирование webhook...")
            
            # Получаем информацию о webhook
            webhook_info = await self.get_webhook_info()
            
            if not webhook_info:
                logger.error("Не удалось получить информацию о webhook")
                return False
            
            url = webhook_info.get('url')
            if not url:
                logger.warning("Webhook не установлен")
                return False
            
            # Проверяем доступность URL
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, timeout=10) as response:
                        logger.info(f"Webhook URL доступен, статус: {response.status}")
                        return True
            except Exception as e:
                logger.error(f"Webhook URL недоступен: {e}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка тестирования webhook: {e}")
            return False

async def main():
    """Основная функция"""
    parser = argparse.ArgumentParser(description="Управление webhook для Telegram бота")
    parser.add_argument(
        "action",
        choices=["set", "delete", "info", "test"],
        help="Действие: set (установить), delete (удалить), info (информация), test (тест)"
    )
    
    args = parser.parse_args()
    
    # Валидация конфигурации
    try:
        WebhookConfig.validate()
    except ValueError as e:
        logger.error(f"Ошибка конфигурации: {e}")
        return
    
    manager = WebhookManager()
    
    if args.action == "set":
        success = await manager.set_webhook()
        if success:
            logger.info("Webhook установлен успешно")
        else:
            logger.error("Ошибка установки webhook")
    
    elif args.action == "delete":
        success = await manager.delete_webhook()
        if success:
            logger.info("Webhook удален успешно")
        else:
            logger.error("Ошибка удаления webhook")
    
    elif args.action == "info":
        await manager.get_webhook_info()
    
    elif args.action == "test":
        success = await manager.test_webhook()
        if success:
            logger.info("Webhook работает корректно")
        else:
            logger.error("Проблемы с webhook")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Операция прервана пользователем")
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        raise
