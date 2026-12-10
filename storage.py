import json
import os

DB_FILE = "users_data.json"

def load_all_users():
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}

def save_all_users(data):
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass

def get_user_settings(user_id):
    users = load_all_users()
    uid = str(user_id)
    if uid not in users:
        users[uid] = {
            "short_mode": True,      # True - краткий факт, False - полный
            "fav_topic": "Космос",   # Любимая тема по умолчанию
            "facts_count": 0         # Счетчик прочитанных фактов
        }
        save_all_users(users)
    return users[uid]

def update_user_settings(user_id, **kwargs):
    users = load_all_users()
    uid = str(user_id)
    settings = get_user_settings(uid)
    settings.update(kwargs)
    users[uid] = settings
    save_all_users(users)
