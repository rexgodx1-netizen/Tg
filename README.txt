
WormGPT Telegram (Render-ready)

Files:
- app.py               : Flask app with two webhook endpoints (/webhook/main/<MAIN_BOT_TOKEN> and /webhook/admin/<ADMIN_BOT_TOKEN>)
- wormgpt_original/    : your original WormGPT project (extracted)
- allowed_users.json   : persistent allowed chat IDs (starts empty)
- requirements.txt
- Procfile

Setup:
1. Push this project to a GitHub repo or upload the ZIP to Render.
2. Set environment variables on Render:
   - MAIN_BOT_TOKEN   (your main bot token)
   - ADMIN_BOT_TOKEN  (your admin bot token)
   - ADMIN_CHAT_ID    (your Telegram chat id, numeric)
   - OPENAI_API_KEY   (optional; used if your main.get_answer expects it)
3. Deploy on Render. The app serves HTTPS automatically.
4. Set webhooks for Telegram bots (replace <your-app> with your Render app URL):
   - Main bot:
     https://api.telegram.org/bot<MAIN_BOT_TOKEN>/setWebhook?url=https://<your-app>.onrender.com/webhook/main/<MAIN_BOT_TOKEN>
   - Admin bot:
     https://api.telegram.org/bot<ADMIN_BOT_TOKEN>/setWebhook?url=https://<your-app>.onrender.com/webhook/admin/<ADMIN_BOT_TOKEN>
5. Use the admin bot (only messages from ADMIN_CHAT_ID are accepted) commands:
   - /add <chat_id>    : allow a user
   - /remove <chat_id> : revoke a user
   - /list             : list allowed users
   - /myid             : get your admin chat id

Notes:
- app.py tries to call wormgpt_original.main.get_answer(api_key, question) first, falling back to get_answer(question).
- Check Render logs if any import or runtime errors occur; adjust function calls in app.py if your main.py uses different function names.
