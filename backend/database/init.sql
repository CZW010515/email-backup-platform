-- 邮件备份系统数据库初始化脚本

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS mail_backup DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE mail_backup;

-- 备份记录表
CREATE TABLE IF NOT EXISTS backup_records (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    backup_time DATETIME NOT NULL COMMENT '备份时间',
    backup_path VARCHAR(500) NOT NULL COMMENT '备份文件路径',
    mail_count INT DEFAULT 0 COMMENT '备份邮件数量',
    backup_size BIGINT DEFAULT 0 COMMENT '备份文件大小(字节)',
    status VARCHAR(20) DEFAULT 'success' COMMENT '备份状态: success/failed',
    encryption_method VARCHAR(50) DEFAULT 'S/MIME' COMMENT '加密方式',
    error_message TEXT COMMENT '错误信息',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_backup_time (backup_time),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='备份记录表';

-- 邮件索引表
CREATE TABLE IF NOT EXISTS mail_index (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    backup_record_id INT NOT NULL COMMENT '备份记录ID',
    mail_id VARCHAR(255) NOT NULL COMMENT '邮件唯一标识',
    subject VARCHAR(500) COMMENT '邮件主题',
    sender VARCHAR(255) COMMENT '发件人',
    recipient VARCHAR(255) COMMENT '收件人',
    mail_date DATETIME COMMENT '邮件日期',
    file_path VARCHAR(500) NOT NULL COMMENT '备份文件路径',
    file_size INT DEFAULT 0 COMMENT '文件大小(字节)',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (backup_record_id) REFERENCES backup_records(id) ON DELETE CASCADE,
    INDEX idx_mail_id (mail_id),
    INDEX idx_backup_record_id (backup_record_id),
    INDEX idx_mail_date (mail_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='邮件索引表';

-- 恢复记录表
CREATE TABLE IF NOT EXISTS restore_records (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    backup_record_id INT NOT NULL COMMENT '备份记录ID',
    mail_ids TEXT NOT NULL COMMENT '恢复的邮件ID列表(JSON格式)',
    restore_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '恢复时间',
    restore_user VARCHAR(100) COMMENT '执行恢复的用户',
    status VARCHAR(20) DEFAULT 'success' COMMENT '恢复状态: success/failed',
    error_message TEXT COMMENT '错误信息',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (backup_record_id) REFERENCES backup_records(id) ON DELETE CASCADE,
    INDEX idx_restore_time (restore_time),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='恢复记录表';

-- 用户表（用于认证）
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    username VARCHAR(100) NOT NULL UNIQUE COMMENT '用户名',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
    role VARCHAR(50) DEFAULT 'user' COMMENT '角色: admin/user',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';

-- 插入默认管理员用户（密码: admin123，实际使用时需要修改）
-- 密码哈希使用 SHA256（与 init_db.py 保持一致）
-- admin123 的 SHA256 哈希: 240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9
INSERT INTO users (username, password_hash, role) 
VALUES ('admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin')
ON DUPLICATE KEY UPDATE username=username;


