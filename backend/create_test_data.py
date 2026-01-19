"""
创建测试数据脚本
用于在没有Maddy服务器的情况下测试系统功能
"""

from app import create_app, db
from app.models import BackupRecord, MailIndex, User
from app.config import DevelopmentConfig
from datetime import datetime, timedelta
import random
import hashlib

app = create_app(DevelopmentConfig)

def create_test_data():
    """创建测试数据"""
    with app.app_context():
        print("开始创建测试数据...")
        
        # 1. 创建测试用户（如果不存在）
        if not User.query.filter_by(username='admin').first():
            password_hash = hashlib.sha256('admin123'.encode()).hexdigest()
            admin = User(
                username='admin',
                password_hash=password_hash,
                role='admin'
            )
            db.session.add(admin)
            print("✓ 创建管理员用户: admin / admin123")
        
        # 2. 创建测试备份记录
        print("创建备份记录...")
        for i in range(5):
            backup_time = datetime.utcnow() - timedelta(days=i*2)
            mail_count = random.randint(10, 50)
            backup_size = random.randint(1000000, 10000000)  # 1MB - 10MB
            
            backup_record = BackupRecord(
                backup_time=backup_time,
                backup_path=f'D:/backup_storage/backup_{backup_time.strftime("%Y%m%d_%H%M%S")}',
                mail_count=mail_count,
                backup_size=backup_size,
                status='success' if i < 4 else 'failed',
                encryption_method='S/MIME'
            )
            db.session.add(backup_record)
            db.session.flush()
            
            # 3. 为每个备份创建邮件索引
            print(f"  创建备份 {i+1} 的邮件索引 ({mail_count} 封邮件)...")
            for j in range(mail_count):
                mail_index = MailIndex(
                    backup_record_id=backup_record.id,
                    mail_id=f'mail_{backup_record.id}_{j}',
                    subject=f'测试邮件主题 {i+1}-{j+1}',
                    sender=f'sender{j+1}@example.com',
                    recipient=f'recipient{j+1}@example.com',
                    mail_date=backup_time - timedelta(hours=j),
                    file_path=f'D:/backup_storage/backup_{backup_time.strftime("%Y%m%d_%H%M%S")}/mail_{j}.eml',
                    file_size=random.randint(1000, 100000)  # 1KB - 100KB
                )
                db.session.add(mail_index)
        
        # 4. 提交所有数据
        db.session.commit()
        print("\n✓ 测试数据创建成功！")
        print(f"  - 用户: admin / admin123")
        print(f"  - 备份记录: 5 条")
        print(f"  - 邮件索引: 约 {sum([random.randint(10, 50) for _ in range(5)])} 条")
        print("\n现在可以访问Web界面查看数据了！")

if __name__ == '__main__':
    create_test_data()


