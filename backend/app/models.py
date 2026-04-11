"""
数据库模型
"""
from datetime import datetime
from app import db


class BackupRecord(db.Model):
    """备份记录表"""
    __tablename__ = 'backup_records'
    
    id = db.Column(db.Integer, primary_key=True)
    backup_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, comment='备份时间')
    backup_path = db.Column(db.String(500), nullable=False, comment='备份文件路径')
    mail_count = db.Column(db.Integer, default=0, comment='备份邮件数量')
    backup_size = db.Column(db.BigInteger, default=0, comment='备份文件大小(字节)')
    status = db.Column(db.String(20), default='success', comment='备份状态: success/failed')
    encryption_method = db.Column(db.String(50), default='S/MIME', comment='加密方式')
    error_message = db.Column(db.Text, comment='错误信息')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    
    # 关联关系
    mails = db.relationship('MailIndex', backref='backup_record', lazy=True, cascade='all, delete-orphan')
    restore_records = db.relationship('RestoreRecord', backref='backup_record', lazy=True)
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'backup_time': self.backup_time.isoformat() if self.backup_time else None,
            'backup_path': self.backup_path,
            'mail_count': self.mail_count,
            'backup_size': self.backup_size,
            'backup_size_mb': round(self.backup_size / 1024 / 1024, 2) if self.backup_size else 0,
            'status': self.status,
            'encryption_method': self.encryption_method,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class MailIndex(db.Model):
    """邮件索引表"""
    __tablename__ = 'mail_index'
    
    id = db.Column(db.Integer, primary_key=True)
    backup_record_id = db.Column(db.Integer, db.ForeignKey('backup_records.id'), nullable=False, comment='备份记录ID')
    mail_id = db.Column(db.String(255), nullable=False, comment='邮件唯一标识')
    subject = db.Column(db.String(500), comment='邮件主题')
    sender = db.Column(db.String(255), comment='发件人')
    recipient = db.Column(db.String(255), comment='收件人')
    # 原始邮箱文件夹（如 INBOX / Sent / Drafts），用于恢复到正确位置
    folder = db.Column(db.String(100), default='INBOX', comment='原始邮箱文件夹')
    mail_date = db.Column(db.DateTime, comment='邮件日期')
    file_path = db.Column(db.String(500), nullable=False, comment='备份文件路径')
    file_size = db.Column(db.Integer, default=0, comment='文件大小(字节)')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    
    # 索引
    db.Index('idx_mail_id', 'mail_id')
    db.Index('idx_backup_record_id', 'backup_record_id')
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'backup_record_id': self.backup_record_id,
            'mail_id': self.mail_id,
            'subject': self.subject,
            'sender': self.sender,
            'recipient': self.recipient,
            'folder': self.folder or 'INBOX',
            'mail_date': self.mail_date.isoformat() if self.mail_date else None,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'file_size_kb': round(self.file_size / 1024, 2) if self.file_size else 0,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class RestoreRecord(db.Model):
    """恢复记录表"""
    __tablename__ = 'restore_records'
    
    id = db.Column(db.Integer, primary_key=True)
    backup_record_id = db.Column(db.Integer, db.ForeignKey('backup_records.id'), nullable=False, comment='备份记录ID')
    mail_ids = db.Column(db.Text, nullable=False, comment='恢复的邮件ID列表(JSON格式)')
    restore_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, comment='恢复时间')
    restore_user = db.Column(db.String(100), comment='执行恢复的用户')
    status = db.Column(db.String(20), default='success', comment='恢复状态: success/failed')
    error_message = db.Column(db.Text, comment='错误信息')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    
    def to_dict(self):
        """转换为字典"""
        import json
        return {
            'id': self.id,
            'backup_record_id': self.backup_record_id,
            'mail_ids': json.loads(self.mail_ids) if self.mail_ids else [],
            'restore_time': self.restore_time.isoformat() if self.restore_time else None,
            'restore_user': self.restore_user,
            'status': self.status,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False, unique=True, comment='用户名')
    password_hash = db.Column(db.String(255), nullable=False, comment='密码哈希')
    role = db.Column(db.String(50), default='user', comment='角色: admin/user')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class SpamKeywordRule(db.Model):
    """违禁词正则（启用项会同步到 Maddy 出站过滤）"""

    __tablename__ = "spam_keyword_rules"

    id = db.Column(db.Integer, primary_key=True)
    pattern = db.Column(db.String(2000), nullable=False, comment="正则表达式")
    label = db.Column(db.String(200), default="", comment="说明")
    enabled = db.Column(db.Boolean, default=True, comment="是否启用")
    is_builtin = db.Column(db.Boolean, default=False, comment="系统内置，禁止删除")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "pattern": self.pattern,
            "label": self.label or "",
            "enabled": bool(self.enabled),
            "is_builtin": bool(self.is_builtin),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SenderBlacklist(db.Model):
    """发件黑名单（完整邮箱小写）"""

    __tablename__ = "sender_blacklist"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False, unique=True, comment="邮箱地址")
    note = db.Column(db.String(200), default="", comment="备注")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "note": self.note or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

