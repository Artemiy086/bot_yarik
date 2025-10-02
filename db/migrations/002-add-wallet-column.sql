-- Добавление колонки wallet в таблицу users
ALTER TABLE users ADD COLUMN IF NOT EXISTS wallet INTEGER DEFAULT 0 NOT NULL;

-- Добавление комментария к колонке
COMMENT ON COLUMN users.wallet IS 'Баланс кошелька пользователя в копейках';

-- Создание индекса для оптимизации запросов по балансу
CREATE INDEX IF NOT EXISTS idx_users_wallet ON users(wallet);

-- Обновление существующих пользователей (если нужно)
-- UPDATE users SET wallet = 0 WHERE wallet IS NULL;
