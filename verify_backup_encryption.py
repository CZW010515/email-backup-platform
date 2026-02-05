#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证备份邮件是否已加密
用法：
  python verify_backup_encryption.py              # 检查最近一次备份
  python verify_backup_encryption.py --path "备份目录路径"  # 检查指定目录
"""
import os
import sys
import argparse
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "backend"))


def looks_like_plain_mail(data: bytes) -> bool:
    """判断内容是否像明文邮件（未加密）：含有典型邮件头"""
    if len(data) < 20:
        return False
    text = data[:2000].decode("utf-8", errors="ignore")
    markers = ("From ", "From:", "To:", "Subject:", "Received:", "Delivered-To:", "Date:", "Message-ID:")
    return any(m in text for m in markers)


def is_likely_base64(data: bytes) -> bool:
    """粗略判断是否为 Base64 编码（简单加密后的形态）"""
    try:
        allowed = set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=\n\r")
        sample = data[:500].strip()
        return len(sample) > 20 and all(b in allowed for b in sample)
    except Exception:
        return False


def check_file(filepath: Path) -> str:
    """
    检查单个 .eml 文件是否加密
    返回: "encrypted" | "plain"
    """
    with open(filepath, "rb") as f:
        raw = f.read(4096)
    if not raw:
        return "unknown"
    if looks_like_plain_mail(raw):
        return "plain"
    # 二进制或 Base64 形态都视为已加密（无法直接当明文邮件读）
    return "encrypted"


def main():
    parser = argparse.ArgumentParser(description="验证备份邮件是否已加密")
    parser.add_argument("--path", type=str, help="指定备份目录路径（例如 backup_storage/20250205_104000）")
    parser.add_argument("--list", action="store_true", help="只列出最近几条备份路径，不检查内容")
    args = parser.parse_args()

    # 备份根目录（与 config 一致）
    basedir = Path(__file__).resolve().parent
    backup_root = basedir / "backup_storage"
    if not backup_root.exists():
        backup_root = Path(os.environ.get("BACKUP_STORAGE_PATH", backup_root))
    if not backup_root.exists():
        print("未找到备份根目录:", backup_root)
        print("请先执行一次备份，或设置环境变量 BACKUP_STORAGE_PATH")
        sys.exit(1)

    if args.list:
        dirs = sorted([d for d in backup_root.iterdir() if d.is_dir()], key=lambda d: d.name, reverse=True)
        print("最近备份目录（按时间倒序）：")
        for d in dirs[:10]:
            print(" ", d)
        return

    if args.path:
        backup_dir = Path(args.path)
        if not backup_dir.is_absolute():
            backup_dir = backup_root / backup_dir
        if not backup_dir.exists():
            print("目录不存在:", backup_dir)
            sys.exit(1)
    else:
        # 取最近一次备份目录
        dirs = sorted([d for d in backup_root.iterdir() if d.is_dir()], key=lambda d: d.name, reverse=True)
        if not dirs:
            try:
                from app import create_app
                from app.config import DevelopmentConfig
                from app.models import BackupRecord
                app = create_app(DevelopmentConfig)
                with app.app_context():
                    rec = BackupRecord.query.order_by(BackupRecord.backup_time.desc()).first()
                    if rec and rec.backup_path and Path(rec.backup_path).exists():
                        backup_dir = Path(rec.backup_path)
                        print("从数据库取最近备份目录:", backup_dir.name)
                    else:
                        print("没有任何备份目录，请先执行一次备份。")
                        sys.exit(1)
            except Exception:
                print("没有任何备份目录，请先执行一次备份。")
                sys.exit(1)
        else:
            backup_dir = dirs[0]
            print("检查最近一次备份目录:", backup_dir.name)

    eml_files = list(backup_dir.glob("*.eml"))
    if not eml_files:
        print("该目录下没有 .eml 文件。")
        sys.exit(0)

    print("检查文件数:", len(eml_files))
    plain_count = 0
    encrypted_count = 0
    for fp in eml_files[:20]:  # 最多检查 20 个
        result = check_file(fp)
        if result == "plain":
            plain_count += 1
            print("  [明文] ", fp.name)
        else:
            encrypted_count += 1
            print("  [已加密] ", fp.name)
    if len(eml_files) > 20:
        print("  ... 其余未逐个列出")

    print()
    if plain_count > 0 and encrypted_count == 0:
        print("结论: 当前备份为 未加密 存储（明文）。")
        print("若需加密，请确保 certs/cert.pem 存在后重新执行备份。")
    elif encrypted_count > 0 and plain_count == 0:
        print("结论: 当前备份为 已加密 存储。")
    else:
        print("结论: 该次备份中既有明文文件也有加密文件，请检查备份时是否启用了 S/MIME 证书。")

    # 可选：从数据库读该次备份记录的 encryption_method
    try:
        from app import create_app
        from app.config import DevelopmentConfig
        from app.models import BackupRecord
        app = create_app(DevelopmentConfig)
        with app.app_context():
            # 通过路径匹配备份记录
            path_str = str(backup_dir)
            rec = BackupRecord.query.filter(BackupRecord.backup_path == path_str).first()
            if not rec and not path_str.endswith(backup_dir.name):
                rec = BackupRecord.query.filter(BackupRecord.backup_path.like(f"%{backup_dir.name}")).first()
            if rec:
                print("数据库记录显示加密方式:", rec.encryption_method or "未设置")
    except Exception as e:
        print("(未读取数据库:", e, ")")


if __name__ == "__main__":
    main()
