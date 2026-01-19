-- 修复用户账户SQL脚本
-- 用户名: admin
-- 密码: admin123
-- 密码哈希: SHA256("admin123") = 240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9

USE mail_backup;

-- 删除旧的admin用户（如果存在）
DELETE FROM users WHERE username = 'admin';

-- 插入新的admin用户
INSERT INTO users (username, password_hash, role, created_at, updated_at)
VALUES (
    'admin',
    '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
    'admin',
    NOW(),
    NOW()
);

-- 验证用户是否创建成功
SELECT id, username, role, created_at FROM users WHERE username = 'admin';

