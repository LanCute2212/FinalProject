"""Change the password of an existing account: python scripts/set_password.py <username>

The account file is the one named by CVA_USERS_FILE. A running site uses the new
password at once, and everyone signed in with the old one has to sign in again.
"""

from __future__ import annotations

import getpass
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.auth import hash_password


def set_password(path: Path, username: str, password: str) -> None:
    config = json.loads(path.read_text(encoding="utf-8"))
    users = config["users"] if isinstance(config, dict) else config
    account = next((user for user in users if user["username"] == username), None)
    if account is None:
        raise ValueError(f"Không có tài khoản {username}. Các tài khoản hiện có: "
                         + ", ".join(user["username"] for user in users))
    account["password_hash"] = hash_password(password)
    # Replace in one step, so the site never reads a half-written file.
    draft = path.with_name(path.name + ".tmp")
    draft.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(draft, path)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    location = os.getenv("CVA_USERS_FILE", "").strip()
    if len(sys.argv) != 2 or not location:
        print("Cách dùng: python scripts/set_password.py <tên tài khoản>" if location
              else "Chưa đặt CVA_USERS_FILE. Hãy mở lại cửa sổ lệnh rồi thử lại.")
        return 2
    password = getpass.getpass("Mật khẩu mới (ít nhất 8 ký tự, không hiện khi gõ): ")
    if password != getpass.getpass("Nhập lại mật khẩu mới: "):
        print("Hai lần nhập không giống nhau, chưa đổi gì.")
        return 1
    try:
        set_password(Path(location), sys.argv[1], password)
    except (OSError, ValueError) as error:
        print(f"Chưa đổi được mật khẩu. {error}")
        return 1
    print(f"Đã đổi mật khẩu cho {sys.argv[1]}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
