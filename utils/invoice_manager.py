import asyncio
import time
from typing import Dict, Optional
from aiogram import Bot
from utils.logger import setup_logger

logger = setup_logger("invoice_manager")

class InvoiceManager:
    def __init__(self):
        self.active_invoices: Dict[str, Dict] = {}  # payment_id -> invoice_data
        self.cleanup_task: Optional[asyncio.Task] = None
        
    def add_invoice(self, payment_id: str, chat_id: int, message_id: int, user_id: int, product: str):
        """Добавляет новый invoice в отслеживание"""
        self.active_invoices[payment_id] = {
            'chat_id': chat_id,
            'message_id': message_id,
            'user_id': user_id,
            'product': product,
            'created_at': time.time(),
            'status': 'active'
        }
        logger.info(f"Добавлен invoice {payment_id} для пользователя {user_id}")
        
    def remove_invoice(self, payment_id: str):
        """Удаляет invoice из отслеживания"""
        if payment_id in self.active_invoices:
            user_id = self.active_invoices[payment_id]['user_id']
            del self.active_invoices[payment_id]
            logger.info(f"Удален invoice {payment_id} для пользователя {user_id}")
            
    def get_invoice(self, payment_id: str) -> Optional[Dict]:
        """Получает информацию об invoice"""
        return self.active_invoices.get(payment_id)
        
    async def cleanup_expired_invoices(self, bot: Bot):
        """Удаляет invoice старше 24 часов"""
        current_time = time.time()
        expired_invoices = []
        
        for payment_id, invoice_data in self.active_invoices.items():
            if current_time - invoice_data['created_at'] > 24 * 3600:  # 24 часа
                expired_invoices.append(payment_id)
                
        for payment_id in expired_invoices:
            invoice_data = self.active_invoices[payment_id]
            try:
                # Пытаемся удалить сообщение с invoice
                await bot.delete_message(
                    chat_id=invoice_data['chat_id'],
                    message_id=invoice_data['message_id']
                )
                logger.info(f"Автоматически удален expired invoice {payment_id} для пользователя {invoice_data['user_id']}")
            except Exception as e:
                logger.error(f"Ошибка при удалении expired invoice {payment_id}: {e}")
            finally:
                del self.active_invoices[payment_id]
                
    async def start_cleanup_task(self, bot: Bot):
        """Запускает задачу периодической очистки"""
        if self.cleanup_task is None or self.cleanup_task.done():
            self.cleanup_task = asyncio.create_task(self._cleanup_loop(bot))
            logger.info("Запущена задача очистки expired invoice")
            
    async def _cleanup_loop(self, bot: Bot):
        """Основной цикл очистки"""
        while True:
            try:
                await self.cleanup_expired_invoices(bot)
                # Проверяем каждые 6 часов
                await asyncio.sleep(6 * 3600)
            except Exception as e:
                logger.error(f"Ошибка в цикле очистки invoice: {e}")
                await asyncio.sleep(3600)  # Ждем час при ошибке
                
    async def stop_cleanup_task(self):
        """Останавливает задачу очистки"""
        if self.cleanup_task and not self.cleanup_task.done():
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
            logger.info("Остановлена задача очистки expired invoice")

# Глобальный экземпляр менеджера
invoice_manager = InvoiceManager() 