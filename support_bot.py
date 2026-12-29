import json, os, time, urllib.request

TOKEN = os.environ.get("BOT_TOKEN") or input("Токен бота поддержки: ").strip()
ADMIN = int(os.environ.get("ADMIN_ID") or input("Ваш ID (если не знаете, введите 0): ") or 0)
FILE = "tickets.json"  # кому отвечать: id пересланного сообщения -> id пользователя
tickets = json.load(open(FILE)) if os.path.exists(FILE) else {}

def api(method, **data):
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}",
        json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)["result"]

def send(chat, text):
    api("sendMessage", chat_id=chat, text=text)

api("setMyCommands", commands=[{"command": "start", "description": "Написать в поддержку"},
                               {"command": "help", "description": "Частые вопросы"}])
print("Бот поддержки работает.")
offset = 0
while True:
    try:
        for upd in api("getUpdates", offset=offset, timeout=30):
            offset = upd["update_id"] + 1
            msg = upd.get("message")
            if not msg or msg["chat"]["type"] != "private":
                continue
            chat, text = msg["chat"]["id"], msg.get("text", "")
            if text == "/id":
                send(chat, f"Ваш ID: {chat}")
            elif text.startswith("/start"):
                send(chat, "Привет! Это поддержка «Карты желаний». Опишите вопрос одним сообщением, можно со скриншотом.")
            elif text.startswith("/help"):
                send(chat, "Цели хранятся только на вашем устройстве. Если что-то сломалось, пришлите скриншот.")
            elif chat == ADMIN:
                user = tickets.get(str(msg.get("reply_to_message", {}).get("message_id")))
                if user:
                    api("copyMessage", chat_id=user, from_chat_id=chat, message_id=msg["message_id"])
                    send(chat, "Ответ отправлен.")
                else:
                    send(chat, "Чтобы ответить, используйте «Ответить» на пересланное сообщение.")
            elif ADMIN:
                copy = api("forwardMessage", chat_id=ADMIN, from_chat_id=chat, message_id=msg["message_id"])
                tickets[str(copy["message_id"])] = chat
                with open(FILE, "w") as f:
                    json.dump(tickets, f)
                send(chat, "Спасибо, сообщение получено. Ответим здесь.")
            else:
                send(chat, "Поддержка ещё настраивается, напишите чуть позже.")
    except Exception as e:
        print("Ошибка:", type(e).__name__, e)
        time.sleep(3)
