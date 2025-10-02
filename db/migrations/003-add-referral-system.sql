-- Добавление системы рефералов
-- Добавляем колонку для хранения ID пригласившего пользователя
ALTER TABLE users ADD COLUMN IF NOT EXISTS referred_by BIGINT;

-- Добавляем колонку для хранения суммы реферальных выплат
ALTER TABLE users ADD COLUMN IF NOT EXISTS referral_earnings INTEGER DEFAULT 0 NOT NULL;

-- Добавляем комментарии к колонкам
COMMENT ON COLUMN users.referred_by IS 'ID пользователя, который пригласил данного пользователя';
COMMENT ON COLUMN users.referral_earnings IS 'Сумма заработанных реферальных выплат в копейках';

-- Создаем индекс для оптимизации запросов по рефералам
CREATE INDEX IF NOT EXISTS idx_users_referred_by ON users(referred_by);

-- Создаем таблицу для истории реферальных выплат
CREATE TABLE IF NOT EXISTS referral_payments (
    id SERIAL PRIMARY KEY,
    referrer_id BIGINT NOT NULL,
    referred_id BIGINT NOT NULL,
    amount INTEGER NOT NULL,
    payment_type VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (referrer_id) REFERENCES users(id),
    FOREIGN KEY (referred_id) REFERENCES users(id)
);

-- Создаем индексы для таблицы реферальных выплат
CREATE INDEX IF NOT EXISTS idx_referral_payments_referrer ON referral_payments(referrer_id);
CREATE INDEX IF NOT EXISTS idx_referral_payments_referred ON referral_payments(referred_id);
CREATE INDEX IF NOT EXISTS idx_referral_payments_created_at ON referral_payments(created_at);
