#!/usr/bin/env python3
"""
Универсальный скрипт для запуска бота в polling или webhook режиме
"""
import sys
import argparse
import asyncio
from utils.logger import setup_logger

logger = setup_logger("bot_runner")

def run_polling():
    """Запуск бота в polling режиме"""
    try:
        logger.info("Запуск бота в polling режиме...")
        from main import main
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Ошибка запуска polling режима: {e}")
        raise

def run_webhook():
    """Запуск бота в webhook режиме"""
    try:
        logger.info("Запуск бота в webhook режиме...")
        from webhook.webhook_server_simple import main
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Webhook сервер остановлен пользователем")
    except Exception as e:
        logger.error(f"Ошибка запуска webhook режима: {e}")
        raise

def main():
    """Основная функция"""
    parser = argparse.ArgumentParser(description="Запуск Telegram бота")
    parser.add_argument(
        "--mode", 
        choices=["polling", "webhook"], 
        default="polling",
        help="Режим работы бота (по умолчанию: polling)"
    )
    
    args = parser.parse_args()
    
    if args.mode == "polling":
        run_polling()
    elif args.mode == "webhook":
        run_webhook()
    else:
        logger.error(f"Неизвестный режим: {args.mode}")
        sys.exit(1)

if __name__ == "__main__":
    main()
