import os
import time
import sqlite3
import logging
import requests

TOKEN = os.environ["BOT_TOKEN"]
API_URL = f"https://api.telegram.org/bot{TOKEN}"
DB_PATH = os.getenv("DATABASE_PATH", "/var/data/users.db")

SUPPORT_MESSAGE = """📢 TITAN ESPORTS BD SUPPORT

মুডের নির্দিষ্ট হোস্টের সাথে সরাসরি যোগাযোগ করুন।

🎮 Mode অনুযায়ী Support ADMIN :

🔹👇BR ADMIN 👇🔹

@TITAN_ESP_BD_SUPPORT

🔹👇CS 2 VS 2 ADMIN 👇🔹

@TEBD_CS_2VS2_HOST

🔹👇 LONE WOLF ADMIN 👇🔹

@TEBD_LONEWOLF_2V2_HOST

🔹👇 LW HEADSHOT ADMIN 👇🔹

@TEBD_LONEWOLF_HEAD_HOST

⚠️ বিশেষ নির্দেশনা: যে মুডের সমস্যা বা সাপোর্ট প্রয়োজন, শুধুমাত্র সেই মুডের হোস্টের সাথেই যোগাযোগ করবেন।

APP : TITANESPORTSBD.live

TG : https://t.me/TITENESPBD
"""

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)

db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS replied_users (
    user_id INTEGER PRIMARY KEY,
    replied_at INTEGER NOT NULL
)
""")
db.commit()


def telegram(method, payload=None):
    response = requests.post(
        f"{API_URL}/{method}",
        json=payload or {},
        timeout=45
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(result.get("description", "Telegram API error"))
    return result["result"]


def handle_business_message(message):
    chat = message.get("chat", {})
    sender = message.get("from", {})
    connection_id = message.get("business_connection_id")

    # Only private incoming messages from real users.
    if chat.get("type") != "private" or not sender or sender.get("is_bot"):
        return
    if not connection_id:
        logging.warning("Message had no business_connection_id; ignored.")
        return

    user_id = sender["id"]
    chat_id = chat["id"]

    # Do not reply to any user already recorded.
    with db:
        found = db.execute(
            "SELECT 1 FROM replied_users WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        if found:
            logging.info("Returning user ignored: %s", user_id)
            return

        # Record first to prevent duplicate replies if Telegram retries update.
        db.execute(
            "INSERT OR IGNORE INTO replied_users (user_id, replied_at) VALUES (?, ?)",
            (user_id, int(time.time()))
        )

    try:
        telegram("sendMessage", {
            "business_connection_id": connection_id,
            "chat_id": chat_id,
            "text": SUPPORT_MESSAGE
        })
        logging.info("First-time support reply sent to user %s", user_id)
    except Exception:
        # If send failed, remove record so a later incoming message can retry.
        with db:
            db.execute("DELETE FROM replied_users WHERE user_id = ?", (user_id,))
        logging.exception("Could not send support reply to user %s", user_id)


def main():
    logging.info("Titan Esports BD Business Support worker starting")

    # This worker uses long polling. Do not run another getUpdates consumer
    # with the same bot token at the same time.
    telegram("deleteWebhook", {"drop_pending_updates": False})

    offset = None
    while True:
        try:
            payload = {
                "timeout": 30,
                "allowed_updates": ["business_connection", "business_message"]
            }
            if offset is not None:
                payload["offset"] = offset

            updates = telegram("getUpdates", payload)

            for update in updates:
                offset = update["update_id"] + 1
                message = update.get("business_message")
                if message:
                    handle_business_message(message)

        except requests.RequestException:
            logging.exception("Network/Telegram request error")
            time.sleep(5)
        except Exception:
            logging.exception("Unexpected worker error")
            time.sleep(5)


if __name__ == "__main__":
    main()
