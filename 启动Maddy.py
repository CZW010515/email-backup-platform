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

def run_command(cmd, check=True, capture_output=False):
    """Run a command and return the result"""
    print(f"Running: {cmd}")
    try:
        if capture_output:
            result = subprocess.run(cmd, shell=True, check=check, 
                                  capture_output=True, text=True)
            return result.returncode, result.stdout, result.stderr
        else:
            result = subprocess.run(cmd, shell=True, check=check)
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
    
    # Step 3: Generate TLS certificates if needed
    print("[Step 3/7] Checking TLS certificates...")
    cert_path = Path("maddy_data/tls/privkey.pem")
    if not cert_path.exists():
        print("TLS certificates not found.")
        print("Generating TLS certificates (this may take a moment)...")
        current_dir = os.getcwd()
        cmd = f'docker run --rm -v "{current_dir}/maddy_data:/data" alpine/openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout /data/tls/privkey.pem -out /data/tls/fullchain.pem -subj "/CN=localhost"'
        returncode, _, _ = run_command(cmd, check=False)
        if returncode != 0:
            print("ERROR: Failed to generate TLS certificates")
            input("Press Enter to exit...")
            sys.exit(1)
        print("OK: TLS certificates generated")
    else:
        print("OK: TLS certificates already exist")
    print()
    
    # Step 4: Update configuration file
    print("[Step 4/8] Updating Maddy configuration...")
    config_content = """# Maddy Mail Server Configuration (Development)
$(hostname) = localhost
$(primary_domain) = localhost
$(local_domains) = localhost

state_dir /data
runtime_dir /tmp

# TLS configuration
tls file /data/tls/fullchain.pem /data/tls/privkey.pem

# Mail storage (SQLite)
storage.imapsql local_storage {
    driver sqlite3
    dsn /data/mail.db
}

# SMTP service (receive mail)
smtp tcp://0.0.0.0:25 {
    hostname localhost
    deliver_to &local_storage
}

# 认证：从 passwd 文件读取用户密码
auth.pass_table local_auth {
    table file /data/passwd
}

# IMAP service (read mail) - 143 明文，993 TLS
imap tcp://0.0.0.0:143 tls://0.0.0.0:993 {
    auth &local_auth
    insecure_auth yes
    tls file /data/tls/fullchain.pem /data/tls/privkey.pem
    storage &local_storage
}
"""
    config_path = Path("maddy_data/maddy.conf")
    config_path.write_text(config_content, encoding='utf-8')
    print("OK: Configuration updated")
    print()
    
    # Step 5: Stop and remove old container
    print("[Step 5/9] Cleaning up old container...")
    run_command("docker stop maddy", check=False)
    run_command("docker rm maddy", check=False)
    print("OK: Old container removed")
    print()
    
    # Step 5b: 修复 mail.db（容器已停止，可安全修改）
    print("[Step 5b/9] Fixing Maddy database (if exists)...")
    try:
        import sqlite3
        db_path = Path("maddy_data/mail.db")
        if db_path.exists():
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
            conn.close()
            if c1 > 0:
                print(f"OK: Fixed {c1} compressAlgo, synced uidnext")
            else:
                print("OK: Database checked (uidnext synced)")
        else:
            print("OK: No existing db, skip")
    except Exception as e:
        print(f"WARNING: DB fix skipped: {e}")
    print()
    
    # Step 5c: 强制刷新 passwd 文件（解决 bcrypt 认证失败）
    print("[Step 5c/9] Updating passwd file with fresh hashes...")
    users = ["test@localhost", "user1@localhost", "user2@localhost", "user3@localhost"]
    password = "test123"
    passwd_file = Path("maddy_data/passwd")
    Path("maddy_data").mkdir(exist_ok=True)
    passwd_lines = []
    for user in users:
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        passwd_lines.append(f"{user}:bcrypt:{password_hash}\n")
    passwd_file.write_text("".join(passwd_lines), encoding='utf-8')
    print("OK: Passwd file updated (test123 for all test users)")
    print()
    
    # Step 6: Start Maddy container
    print("[Step 6/9] Starting Maddy container...")
    current_dir = os.getcwd()
    cmd = f'docker run -d --name maddy -p 25:25 -p 143:143 -p 993:993 -v "{current_dir}/maddy_data:/data" -e MADDY_HOSTNAME=localhost -e MADDY_DOMAIN=localhost foxcpp/maddy:latest'
    returncode, _, _ = run_command(cmd, check=False)
    if returncode != 0:
        print("ERROR: Failed to start Maddy container")
        print()
        print("Please check:")
        print("1. Docker Desktop is running")
        print("2. Ports 25, 143, 993 are not in use by other programs")
        print("3. View logs: docker logs maddy")
        input("Press Enter to exit...")
        sys.exit(1)
    print("OK: Container started")
    print()
    
    # Step 7: Wait for container to be ready
    print("[Step 7/9] Waiting for container to initialize...")
    print("Waiting 10 seconds...")
    time.sleep(10)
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
        
        if not db_path.exists():
            print("WARNING: Database file not found, skipping user creation")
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
            
            # compressAlgo 和 uidnext 已在 Step 5b 修复（容器停止时）
            conn.commit()
            conn.close()
            
            # Write passwd file
            if passwd_entries:
                passwd_file.write_text(existing_content + "".join(passwd_entries), encoding='utf-8')
                print(f"OK: Passwd file updated with {len(passwd_entries)} new users")
            
            success_count = len(users)
            print(f"OK: All {len(users)} users created/verified")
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
