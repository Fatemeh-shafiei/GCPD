#!/usr/bin/env python3
import subprocess
from datetime import datetime, timedelta

# کامیت‌هایی که می‌خوای با تاریخاشون
COMMITS = [
    ("5771a0dea1dce7d6de02d5df8e0aeb1b0e7f0a3c", "2026-02-27 10:59:11"),
    
]

# ساختن کالبک با تمام شرط‌ها
callback_lines = []
for hash_id, date_str in COMMITS:
    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    timestamp = int(dt.timestamp())
    
    callback_lines.append(f"""
if commit.original_id and commit.original_id.startswith(b"{hash_id[:12]}"):
    commit.author_date = b"{timestamp} +0330"
    commit.committer_date = b"{timestamp} +0330"
    print(f"✅ Fixed {{commit.original_id.decode()[:8]}} -> {date_str}")
""")

callback_code = "import re\n" + "\n".join(callback_lines)

# ذخیره در فایل موقت
with open("/tmp/fix_dates.py", "w") as f:
    f.write(callback_code)

print("🏃 در حال اجرا...")
cmd = 'git filter-repo --force --commit-callback "$(cat /tmp/fix_dates.py)"'
result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

print(result.stdout)
if result.stderr:
    print("خطا:", result.stderr)
