CREATE TABLE IF NOT EXISTS users (
    id BIGINT PRIMARY KEY NOT NULL,
    first_name VARCHAR(255) NOT NULL,
    status SMALLINT DEFAULT 0 NOT NULL CHECK (status IN (0, 1)),
    referrals_count SMALLINT DEFAULT 0 NOT NULL
);


DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes 
        WHERE indexname = 'idx_users_id' 
        AND tablename = 'users'
    ) THEN
        CREATE UNIQUE INDEX idx_users_id ON users(id);
    END IF;
END $$;