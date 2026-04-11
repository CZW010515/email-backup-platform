#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Maddy Mail Server - Complete Setup (Python Version)
This script replaces the batch file to avoid Windows batch script issues.
"""
import subprocess
import sys
import os
import time
from pathlib import Path
import bcrypt

def run_command(cmd, check=True, capture_output=False, cwd=None):
    """Run a command; cwd 用于在项目根执行 docker build。"""
    print(f"Running: {cmd}" + (f"  (cwd={cwd})" if cwd else ""))
    try:
        if capture_output:
            result = subprocess.run(
                cmd,
                shell=True,
                check=check,
                capture_output=True,
                text=True,
                cwd=cwd,
            )
            return result.returncode, result.stdout, result.stderr
        else:
            result = subprocess.run(cmd, shell=True, check=check, cwd=cwd)
            return result.returncode, None, None
    except subprocess.CalledProcessError as e:
        if check:
            print(f"ERROR: Command failed with code {e.returncode}")
            return e.returncode, None, None
        return e.returncode, None, None


def main():
    print("=" * 50)
    print("Maddy Mail Server - Complete Setup")
    print("=" * 50)
    print()
    
    # Step 1: Check Docker
    print("[Step 1/7] Checking Docker installation...")
    returncode, _, _ = run_command("docker --version", check=False)
    if returncode != 0:
        print("ERROR: Docker not found")
        print("Please install Docker Desktop first")
        input("Press Enter to exit...")
        sys.exit(1)
    print("OK: Docker is installed")
    print()
    
    print("[Step 1/7] Checking Docker is running...")
    returncode, _, _ = run_command("docker ps", check=False)
    if returncode != 0:
        print("ERROR: Docker is not running")
        print("Please start Docker Desktop")
        input("Press Enter to exit...")
        sys.exit(1)
    print("OK: Docker is running")
    print()
    
    # Step 2: Create directories
    print("[Step 2/7] Creating directories...")
    Path("maddy_data").mkdir(exist_ok=True)
    Path("maddy_data/tls").mkdir(exist_ok=True)
    print("OK: Directories created")
    print()
    
    # Step 3: 第一套证书 —— TLS（仅供 Maddy 传输加密用）
    print("[Step 3/8] 第一套证书：TLS（给 Maddy 用，传输过程中加密）...")
    tls_key = Path("maddy_data/tls/privkey.pem")
    if not tls_key.exists():
        print("  TLS 证书不存在，正在生成（用于 IMAP 993 / SMTP TLS）...")
        current_dir = os.getcwd()
        # 必须带 SAN，否则 Thunderbird 等会报 tls: bad certificate
        cmd = (
            f'docker run --rm -v "{current_dir}/maddy_data:/data" alpine/openssl req -x509 -nodes -days 365 '
            '-newkey rsa:2048 -keyout /data/tls/privkey.pem -out /data/tls/fullchain.pem '
            '-subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,DNS:localhost.localdomain,IP:127.0.0.1"'
        )
        returncode, _, _ = run_command(cmd, check=False)
        if returncode != 0:
            print("ERROR: TLS 证书生成失败")
            input("Press Enter to exit...")
            sys.exit(1)
        print("  OK: TLS 证书已生成 -> maddy_data/tls/")
    else:
        print("  OK: TLS 证书已存在 -> maddy_data/tls/")
    print()

    # Step 3b: 第二套证书 —— S/MIME（仅供备份/恢复 邮件内容加密用）
    print("[Step 3b/8] 第二套证书：S/MIME（给备份脚本用，邮件内容加密）...")
    certs_dir = Path("certs")
    smime_cert = certs_dir / "cert.pem"
    smime_key = certs_dir / "key.pem"
    if not smime_cert.exists() or not smime_key.exists():
        print("  S/MIME 证书不存在，正在生成 -> certs/")
        certs_dir.mkdir(exist_ok=True)
        try:
            sys.path.insert(0, os.getcwd())
            from backup_script.encryption import generate_test_certificate
            generate_test_certificate()
            print("  OK: S/MIME 证书已生成 -> certs/cert.pem, certs/key.pem")
        except Exception as e:
            print(f"  WARNING: S/MIME 证书生成失败: {e}")
            print("  可稍后运行: python 生成S-MIME证书.py")
    else:
        print("  OK: S/MIME 证书已存在 -> certs/")
    print()

    # Step 4: 使用仓库内 maddy_data/maddy.conf（含 SMTP check）
    print("[Step 4/8] Maddy 配置：maddy_data/maddy.conf（SMTP 违禁词/黑名单检查）...")
    print()
    
    # Step 5: Stop and remove old container
    print("[Step 5/9] Cleaning up old container...")
    run_command("docker stop maddy", check=False)
    run_command("docker rm maddy", check=False)
    print("OK: Old container removed")
    print()
    
    # Step 5b: 修复或重建 mail.db（容器已停止，可安全修改）
    print("[Step 5b/9] Fixing Maddy database (if exists)...")
    db_path = Path("maddy_data/mail.db")
    conn = None
    if db_path.exists():
        try:
            import sqlite3
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            # 修复 compressAlgo NULL
            cursor.execute("UPDATE msgs SET compressAlgo = '' WHERE compressAlgo IS NULL")
            c1 = cursor.rowcount
            # 修复 uidnext，避免 UNIQUE constraint failed: msgs.mboxId, msgs.msgId
            cursor.execute("""
                UPDATE mboxes SET uidnext = (
                    SELECT COALESCE(MAX(msgId), 0) + 1 FROM msgs WHERE mboxId = mboxes.id
                )
            """)
            conn.commit()
            if c1 > 0:
                print(f"OK: Fixed {c1} compressAlgo, synced uidnext")
            else:
                print("OK: Database checked (uidnext synced)")
        except Exception as e:
            err_msg = str(e).lower()
            if "malformed" in err_msg or "disk i/o" in err_msg or "invalid" in err_msg:
                # 先关闭连接，否则本进程会占用文件导致无法重命名
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
                    conn = None
                backup_path = Path("maddy_data/mail.db.bak.corrupted")
                try:
                    if backup_path.exists():
                        backup_path.unlink()
                    db_path.rename(backup_path)
                    print(f"WARNING: 数据库已损坏，已备份为 mail.db.bak.corrupted 并删除原文件。")
                    print("  Maddy 启动时会自动创建新的空数据库。")
                except OSError as oe:
                    # 文件被其他程序占用（如 WinError 32）
                    import shutil
                    try:
                        shutil.copy2(db_path, backup_path)
                        db_path.unlink()
                        print(f"WARNING: 数据库已损坏，已复制到 mail.db.bak.corrupted 并删除原文件。")
                    except OSError:
                        print(f"WARNING: 数据库已损坏，且文件被占用无法移动。请先关闭可能使用 mail.db 的程序")
                        print("  （如备份脚本、Flask、其他终端），然后手动删除 maddy_data\\mail.db 再重新运行本脚本。")
                        input("Press Enter to exit...")
                        sys.exit(1)
            else:
                print(f"WARNING: DB fix skipped: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    else:
        print("OK: No existing db, skip")
    print()
    
    # Step 5c: 强制刷新 passwd 文件（解决 bcrypt 认证失败）
    print("[Step 5c/9] Updating passwd file with fresh hashes...")
    users = ["test@localhost", "user1@localhost", "user2@localhost", "user3@localhost"]
    password = "test123"
    # 为后端/备份脚本准备默认环境变量（同进程或同终端启动时会生效）
    os.environ.setdefault("FORCE_IMAP_BACKUP", "true")
    os.environ.setdefault("BACKUP_IMAP_USERS", ",".join(users))
    passwd_file = Path("maddy_data/passwd")
    Path("maddy_data").mkdir(exist_ok=True)
    passwd_lines = []
    for user in users:
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        passwd_lines.append(f"{user}:bcrypt:{password_hash}\n")
    passwd_file.write_text("".join(passwd_lines), encoding='utf-8')
    print("OK: Passwd file updated (test123 for all test users)")
    print()
    
    # Step 6: 构建镜像 + 同步脚本 + 启动（命名卷 + host 配置 rw，便于写拦截日志）
    print("[Step 6/9] Ensuring Docker volume 'maddy_data' exists...")
    run_command("docker volume create maddy_data", check=False)

    project_root = Path(__file__).resolve().parent
    host_maddy = (project_root / "maddy_data").resolve()
    host_maddy.mkdir(parents=True, exist_ok=True)

    mp = host_maddy / "mail_policy.json"
    if not mp.is_file():
        mp.write_text(
            '{"forbidden_patterns":[],"sender_blacklist":[]}',
            encoding="utf-8",
        )

    print("[Step 6/9] Building Maddy image (Dockerfile.maddy)...")
    df = project_root / "Dockerfile.maddy"
    if not df.is_file():
        print(f"ERROR: 缺少 {df}")
        input("Press Enter to exit...")
        sys.exit(1)
    build_rc, _, _ = run_command(
        "docker build -f Dockerfile.maddy -t maddy-mail-backup:latest .",
        check=False,
        cwd=str(project_root),
    )
    if build_rc != 0:
        print("ERROR: docker build 失败")
        input("Press Enter to exit...")
        sys.exit(1)

    try:
        import shutil

        src = project_root / "backup_script" / "spam_filter.py"
        dst = host_maddy / "spam_filter.py"
        if src.is_file():
            shutil.copy2(src, dst)
            print("OK: Copied spam_filter.py -> maddy_data/")
    except Exception as e:
        print(f"  WARNING: copy spam_filter: {e}")

    print("[Step 6/9] Starting Maddy container...")
    print(f"         maddy_data:/data + {host_maddy} -> /host_maddy_data (rw)")
    cmd = (
        "docker run -d --name maddy "
        "-p 465:465 -p 993:993 "
        "-v maddy_data:/data "
        f'-v "{host_maddy}:/host_maddy_data:rw" '
        "-e MADDY_HOSTNAME=localhost "
        "-e MADDY_DOMAIN=localhost "
        "maddy-mail-backup:latest"
    )
    returncode, _, _ = run_command(cmd, check=False)
    if returncode != 0:
        print("ERROR: Failed to start Maddy container")
        print()
        print("Please check:")
        print("1. Docker Desktop is running")
        print("2. Ports 465, 993 are not in use by other programs")
        print("3. View logs: docker logs maddy")
        input("Press Enter to exit...")
        sys.exit(1)
    print("OK: Container started")
    print()

    time.sleep(2)
    _rc_ins, _out_ins, _ = run_command(
        'docker inspect -f "{{.State.Running}}" maddy',
        check=False,
        capture_output=True,
    )
    if _rc_ins != 0 or (_out_ins or "").strip().lower() != "true":
        print("ERROR: 容器未在运行")
        run_command("docker logs maddy 2>&1", check=False)
        input("Press Enter to exit...")
        sys.exit(1)

    print("[Step 7/9] Waiting for container to initialize...")
    print("Waiting for /data/mail.db inside container...")
    max_wait = 45
    waited = 0
    while waited < max_wait:
        rc_db, _, _ = run_command(
            "docker exec maddy test -f /data/mail.db",
            check=False,
        )
        if rc_db == 0:
            time.sleep(5)
            print(f"OK: mail.db ready after ~{waited + 5}s")
            break
        time.sleep(1)
        waited += 1
        if waited % 5 == 0:
            print(f"  Waiting... ({waited}s)")
    else:
        print("WARNING: /data/mail.db not found after 45s, continuing anyway...")
    print()
    
    # Verify container is running
    print("Checking container status...")
    returncode, output, _ = run_command('docker ps --filter "name=maddy" --format "{{.Status}}"', 
                                      check=False, capture_output=True)
    if returncode == 0 and output and "Up" in output:
        print(f"OK: Container is running - {output.strip()}")
    else:
        print("ERROR: Container failed to start")
        print()
        print("Container status:")
        run_command('docker ps -a --filter "name=maddy"', check=False)
        print()
        print("Container logs:")
        run_command("docker logs maddy", check=False)
        print()
        input("Press Enter to exit...")
        sys.exit(1)
    print()
    
    # Step 8: Create test users in database (users + mboxes)
    print("[Step 8/9] Creating test users in database...")
    print("Waiting 3 seconds before creating users...")
    time.sleep(3)
    print()
    
    users = ["test@localhost", "user1@localhost", "user2@localhost", "user3@localhost"]
    password = "test123"
    success_count = 0
    
    # Import database manipulation
    try:
        import sqlite3
        import time as time_module
        
        db_path = Path("maddy_data/mail.db")
        passwd_file = Path("maddy_data/passwd")

        print("  Stopping maddy briefly to copy mail.db for user setup...")
        run_command("docker stop maddy", check=False)
        time.sleep(2)
        cp_out_rc, _, _ = run_command(
            f'docker cp maddy:/data/mail.db "{db_path.resolve()}"',
            check=False,
        )
        if cp_out_rc != 0 or not db_path.exists():
            print("WARNING: Could not copy mail.db from container, skipping DB user creation")
            run_command("docker start maddy", check=False)
            time.sleep(4)
        else:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            
            # Create passwd file entries
            passwd_entries = []
            if passwd_file.exists():
                existing_content = passwd_file.read_text(encoding='utf-8')
            else:
                existing_content = ""
            
            for user in users:
                print(f"Creating user: {user}")
                
                # Create user in database
                cursor.execute("SELECT id FROM users WHERE username = ?", (user,))
                user_row = cursor.fetchone()
                
                if user_row:
                    user_id = user_row[0]
                    print(f"  INFO: User already exists in database (ID: {user_id})")
                else:
                    cursor.execute("INSERT INTO users (username, msgsizelimit, inboxId) VALUES (?, ?, ?)", 
                                 (user, None, 0))
                    user_id = cursor.lastrowid
                    print(f"  OK: User created in database (ID: {user_id})")
                
                # Create INBOX mailbox
                cursor.execute("SELECT id FROM mboxes WHERE uid = ? AND name = 'INBOX'", (user_id,))
                mbox_row = cursor.fetchone()
                
                if mbox_row:
                    inbox_id = mbox_row[0]
                    print(f"  INFO: INBOX already exists (ID: {inbox_id})")
                else:
                    uidvalidity = int(time_module.time())
                    cursor.execute("""
                        INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (user_id, "INBOX", 0, 0, 0, 1, uidvalidity, "\\Inbox", 0))
                    inbox_id = cursor.lastrowid
                    cursor.execute("UPDATE users SET inboxId = ? WHERE id = ?", (inbox_id, user_id))
                    print(f"  OK: INBOX created (ID: {inbox_id})")
                
                # Add to passwd file
                if f"{user}:" not in existing_content:
                    password_bytes = password.encode('utf-8')
                    password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode('utf-8')
                    # Maddy pass_table 需要 bcrypt: 前缀
                    passwd_entries.append(f"{user}:bcrypt:{password_hash}\n")
                    print(f"  OK: Password hash prepared for passwd file")
                else:
                    print(f"  INFO: User already in passwd file")
                print()
            
            # Step 8b: 为所有用户创建/修复 Sent 文件夹（确保所有用户都有 Sent 文件夹）
            print()
            print("[Step 8b/9] Ensuring Sent folders exist for all users...")
            sent_count = 0
            fixed_count = 0
            
            # 获取数据库中所有用户（不仅仅是刚创建的用户）
            cursor.execute("SELECT id, username FROM users")
            all_users = cursor.fetchall()
            
            for user_id, username in all_users:
                cursor.execute("SELECT id, specialuse, uidvalidity FROM mboxes WHERE uid = ? AND name = 'Sent'", (user_id,))
                sent_mbox = cursor.fetchone()
                
                if not sent_mbox:
                    # 创建 Sent 文件夹
                    uidvalidity = int(time_module.time())
                    cursor.execute("""
                        INSERT INTO mboxes (uid, name, sub, mark, msgsizelimit, uidnext, uidvalidity, specialuse, msgsCount)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (user_id, "Sent", 0, 0, 0, 1, uidvalidity, "\\Sent", 0))
                    sent_count += 1
                    print(f"  OK: Sent folder created for {username}")
                else:
                    # 检查并修复现有 Sent 文件夹的配置
                    mbox_id, specialuse, uidvalidity = sent_mbox
                    needs_fix = False
                    
                    if specialuse != "\\Sent":
                        cursor.execute("UPDATE mboxes SET specialuse = ? WHERE id = ?", ("\\Sent", mbox_id))
                        needs_fix = True
                    
                    if not uidvalidity or uidvalidity == 0:
                        uidvalidity = int(time_module.time())
                        cursor.execute("UPDATE mboxes SET uidvalidity = ? WHERE id = ?", (uidvalidity, mbox_id))
                        needs_fix = True
                    
                    if needs_fix:
                        fixed_count += 1
                        print(f"  OK: Sent folder fixed for {username}")
            
            if sent_count > 0 or fixed_count > 0:
                if sent_count > 0:
                    print(f"OK: Created {sent_count} Sent folders")
                if fixed_count > 0:
                    print(f"OK: Fixed {fixed_count} Sent folders")
            else:
                print("OK: All Sent folders already exist and are properly configured")
            
            # compressAlgo 和 uidnext 已在 Step 5b 修复（容器停止时）
            # 提交所有更改（包括用户创建和 Sent 文件夹创建/修复）
            conn.commit()
            conn.close()
            
            # Write passwd file
            if passwd_entries:
                passwd_file.write_text(existing_content + "".join(passwd_entries), encoding='utf-8')
                print(f"OK: Passwd file updated with {len(passwd_entries)} new users")
            
            success_count = len(users)
            print(f"OK: All {len(users)} users created/verified")

            run_command(
                f'docker cp "{passwd_file.resolve()}" maddy:/data/passwd',
                check=False,
            )
            run_command(f'docker cp "{db_path.resolve()}" maddy:/data/mail.db', check=False)
            run_command("docker start maddy", check=False)
            time.sleep(5)
            print("OK: passwd + mail.db synced to container, maddy restarted")

            # Step 8c: 通过 IMAP 创建/验证 Sent 文件夹（确保 Maddy 识别）
            print()
            print("[Step 8c/9] Creating/verifying Sent folders via IMAP...")
            try:
                import ssl
                import imaplib
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                
                verified_count = 0
                for username in users:
                    try:
                        with imaplib.IMAP4_SSL("localhost", 993, ssl_context=context, timeout=5) as mail:
                            mail.login(username, password)
                            try:
                                status, data = mail.select("Sent")
                                if status == 'OK':
                                    verified_count += 1
                                    print(f"  OK: {username} - Sent folder accessible")
                                else:
                                    # 如果选择失败，尝试通过 IMAP 创建
                                    print(f"  INFO: {username} - Creating Sent folder via IMAP...")
                                    result = mail.create("Sent")
                                    if result[0] == 'OK':
                                        verified_count += 1
                                        print(f"  OK: {username} - Sent folder created via IMAP")
                                    else:
                                        print(f"  WARNING: {username} - IMAP create failed: {result}")
                            except Exception as e:
                                # 如果选择失败，尝试创建
                                try:
                                    result = mail.create("Sent")
                                    if result[0] == 'OK':
                                        verified_count += 1
                                        print(f"  OK: {username} - Sent folder created via IMAP")
                                    else:
                                        print(f"  WARNING: {username} - IMAP create failed: {result}")
                                except Exception as e2:
                                    print(f"  WARNING: {username} - IMAP operation failed: {str(e2)[:50]}")
                    except Exception as e:
                        print(f"  WARNING: {username} - IMAP connection failed: {str(e)[:50]}")
                
                if verified_count > 0:
                    print(f"OK: {verified_count}/{len(users)} users' Sent folders are accessible")
            except Exception as e:
                print(f"WARNING: IMAP verification skipped: {e}")
    except ImportError:
        print("WARNING: sqlite3 not available, using fallback method")
        # Fallback to old method
        for user in users:
            print(f"Creating user: {user}")
            cmd = f'docker exec maddy maddy creds create {user} {password}'
            returncode, stdout, stderr = run_command(cmd, check=False, capture_output=True)
            if returncode != 0:
                try:
                    password_bytes = password.encode('utf-8')
                    password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode('utf-8')
                    # Maddy pass_table 需要 bcrypt: 前缀
                    passwd_entry = f"{user}:bcrypt:{password_hash}\n"
                    passwd_file = Path("maddy_data/passwd")
                    existing_content = passwd_file.read_text(encoding='utf-8') if passwd_file.exists() else ""
                    if f"{user}:" not in existing_content:
                        passwd_file.write_text(existing_content + passwd_entry, encoding='utf-8')
                        print(f"  OK: {user} created (password hash written)")
                        success_count += 1
                except Exception as e:
                    print(f"  ERROR: {e}")
            else:
                success_count += 1
            print()
    except Exception as e:
        print(f"ERROR: Failed to create users: {e}")
        success_count = 0
    
    print()
    print("=" * 50)
    print("Setup Complete!")
    print("=" * 50)
    print()
    print(f"Test users created: {success_count}/{len(users)}")
    print(f"Users: {', '.join(users)}")
    print(f"Password: {password}")
    print()
    print("Next steps:")
    print("1. Test connection: python test_maddy_connection.py")
    print("2. Send test emails: python 发送测试邮件.py")
    print("3. View logs: docker logs maddy")
    print()
    print("传输加密：本系统默认使用 993 端口 (IMAP over TLS)。")
    print("  若备份/恢复走 143，则为明文；请配置 MADDY_PORT=993、MADDY_USE_SSL=true 以启用传输加密。")
    print()
    input("Press Enter to exit...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nScript interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nERROR: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
        sys.exit(1)
