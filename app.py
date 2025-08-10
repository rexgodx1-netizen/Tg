
"""
Flask app integrating WormGPT with Telegram webhook-based bots (main + admin).
Deploy on Render (or any host supporting HTTPS), then set Telegram webhooks to:
  https://<your-app>.onrender.com/webhook/main/<MAIN_BOT_TOKEN>
  https://<your-app>.onrender.com/webhook/admin/<ADMIN_BOT_TOKEN>

Environment variables expected:
  - MAIN_BOT_TOKEN : token for the main Telegram bot (from BotFather)
  - ADMIN_BOT_TOKEN: token for the admin Telegram bot
  - ADMIN_CHAT_ID  : your Telegram chat id (numeric) - only this id can use admin commands
  - OPENAI_API_KEY : your OpenAI API key (optional if main.wormgpt uses its own key function)

Files:
  - allowed_users.json : persistent list of allowed chat IDs
"""

from flask import Flask, request, jsonify
import os, json, requests, traceback

# import wormgpt original module
import sys
pkg_path = os.path.join(os.path.dirname(__file__), "wormgpt_original")
if pkg_path not in sys.path:
    sys.path.insert(0, pkg_path)

try:
    import main as worm_main
except Exception as e:
    worm_main = None
    print("Failed to import wormgpt original main.py:", e)
    traceback.print_exc()

MAIN_BOT_TOKEN = os.environ.get("8376419830:AAEpWxBU_Ho0YdGTtoj7G_Pway0dYJzDpC0", "")
ADMIN_BOT_TOKEN = os.environ.get("8318003312:AAFSo3d4R-9J7HEDlpXvALcfbhAVZqy1nSc", "")
ADMIN_CHAT_ID = os.environ.get("1644919508", "")
OPENAI_API_KEY = os.environ.get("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", "")

if not MAIN_BOT_TOKEN or not ADMIN_BOT_TOKEN or not ADMIN_CHAT_ID:
    print("Warning: MAIN_BOT_TOKEN, ADMIN_BOT_TOKEN and ADMIN_CHAT_ID should be set as env vars for full functionality.")

ALLOWED_FILE = "allowed_users.json"

def load_allowed():
    if not os.path.exists(ALLOWED_FILE):
        return []
    try:
        with open(ALLOWED_FILE, "r") as f:
            return json.load(f)
    except:
        return []

def save_allowed(lst):
    with open(ALLOWED_FILE, "w") as f:
        json.dump(lst, f)

def send_message(bot_token, chat_id, text):
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        requests.post(url, json={"chat_id": chat_id, "text": text})
    except Exception as e:
        print("Failed to send message:", e)

def get_wormgpt_reply(question):
    # Prefer worm_main.get_answer(api_key, question) else try get_answer(question)
    if not worm_main:
        return "Error: WormGPT core not available on server."
    try:
        ga = getattr(worm_main, "get_answer", None)
        if ga:
            try:
                # try two-arg
                return ga(OPENAI_API_KEY or (getattr(worm_main, "get_api_key", lambda: "")()), question)
            except TypeError:
                return ga(question)
        else:
            return "Error: get_answer() not found in WormGPT module."
    except Exception as e:
        traceback.print_exc()
        return f"Error while generating reply: {e}"

app = Flask(__name__)

@app.route("/")
def index():
    return "WormGPT Telegram webhook app is running."

@app.route("/webhook/main/<token>", methods=["POST"])
def webhook_main(token):
    # verify token matches MAIN_BOT_TOKEN for basic security
    if token != MAIN_BOT_TOKEN:
        return jsonify({"ok": False, "error": "invalid token"}), 403
    data = request.get_json(force=True)
    # Basic message extraction
    msg = data.get("message") or data.get("edited_message")
    if not msg:
        return jsonify({"ok": True})
    chat = msg.get("chat", {})
    chat_id = chat.get("id")
    text = msg.get("text", "")
    if not chat_id:
        return jsonify({"ok": True})
    allowed = load_allowed()
    if chat_id not in allowed:
        send_message(MAIN_BOT_TOKEN, chat_id, "🚫 You are not authorized to use this bot. Contact the admin.")
        return jsonify({"ok": True})
    # get reply from wormgpt
    reply = get_wormgpt_reply(text)
    # Send reply back
    # respect Telegram limits; split if necessary
    MAX = 4000
    if not isinstance(reply, str):
        reply = str(reply)
    if len(reply) <= MAX:
        send_message(MAIN_BOT_TOKEN, chat_id, reply)
    else:
        import textwrap
        parts = textwrap.wrap(reply, MAX, break_long_words=True)
        for p in parts:
            send_message(MAIN_BOT_TOKEN, chat_id, p)
    return jsonify({"ok": True})

@app.route("/webhook/admin/<token>", methods=["POST"])
def webhook_admin(token):
    if token != ADMIN_BOT_TOKEN:
        return jsonify({"ok": False, "error": "invalid token"}), 403
    data = request.get_json(force=True)
    msg = data.get("message") or data.get("edited_message")
    if not msg:
        return jsonify({"ok": True})
    chat = msg.get("chat", {})
    chat_id = str(chat.get("id"))
    text = msg.get("text", "") or ""
    # Only admin chat allowed
    if chat_id != str(ADMIN_CHAT_ID):
        send_message(ADMIN_BOT_TOKEN, chat_id, "🚫 You are not authorized to use admin commands.")
        return jsonify({"ok": True})
    parts = text.strip().split()
    cmd = parts[0].lower() if parts else ""
    allowed = load_allowed()
    if cmd in ("/add", "/allow") and len(parts) == 2:
        try:
            uid = int(parts[1])
            if uid not in allowed:
                allowed.append(uid)
                save_allowed(allowed)
                send_message(ADMIN_BOT_TOKEN, chat_id, f"✅ Added {uid} to allowed list.")
            else:
                send_message(ADMIN_BOT_TOKEN, chat_id, f"ℹ️ {uid} is already allowed.")
        except:
            send_message(ADMIN_BOT_TOKEN, chat_id, "Usage: /add <chat_id>")
    elif cmd in ("/remove", "/revoke") and len(parts) == 2:
        try:
            uid = int(parts[1])
            if uid in allowed:
                allowed.remove(uid)
                save_allowed(allowed)
                send_message(ADMIN_BOT_TOKEN, chat_id, f"❌ Removed {uid} from allowed list.")
            else:
                send_message(ADMIN_BOT_TOKEN, chat_id, f"ℹ️ {uid} was not in allowed list.")
        except:
            send_message(ADMIN_BOT_TOKEN, chat_id, "Usage: /remove <chat_id>")
    elif cmd == "/list":
        send_message(ADMIN_BOT_TOKEN, chat_id, "Allowed users:\n" + (", ".join(map(str, allowed)) or "none"))
    elif cmd == "/myid":
        send_message(ADMIN_BOT_TOKEN, chat_id, f"Your admin id: {chat_id}")
    else:
        send_message(ADMIN_BOT_TOKEN, chat_id, "Admin commands: /add <id>, /remove <id>, /list, /myid")
    return jsonify({"ok": True})

if __name__ == "__main__":
    # create allowed file if missing
    if not os.path.exists(ALLOWED_FILE):
        save_allowed([])
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
