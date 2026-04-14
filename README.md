# 🐦 Twitter Keyword Monitor → Telegram Alerter

Real-time Twitter monitoring tool. Searches keywords every 5 minutes and sends
Telegram alerts for new tweets.

---

## 📁 ফাইল স্ট্রাকচার

```
twitter_monitor/
├── main.py            ← মূল স্ক্রিপ্ট
├── keywords.txt       ← আপনার কীওয়ার্ড লিস্ট
├── requirements.txt   ← Python packages
├── railway.toml       ← Railway config
└── .gitignore
```

---

## ⚙️ Step 1 — Telegram Bot তৈরি করুন

1. Telegram-এ **@BotFather** খুলুন
2. `/newbot` টাইপ করুন
3. Bot-এর নাম দিন (যেমন: `My Twitter Monitor`)
4. Username দিন (যেমন: `my_twitter_monitor_bot`)
5. **Bot Token** কপি করুন → এটা দরকার হবে

### Chat ID বের করুন:
1. আপনার Bot-কে একটা message পাঠান (যেকোনো কিছু)
2. এই URL ব্রাউজারে খুলুন:
   ```
   https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates
   ```
3. `"chat":{"id": 123456789}` — এই নম্বরটাই আপনার **Chat ID**

---

## ⚙️ Step 2 — Railway-তে Deploy করুন

### 2.1 — GitHub Repository তৈরি করুন
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/twitter-monitor.git
git push -u origin main
```

### 2.2 — Railway Project তৈরি করুন
1. [railway.app](https://railway.app) → **New Project**
2. **Deploy from GitHub repo** → আপনার repo select করুন
3. Deploy শুরু হবে (এখনো কাজ করবে না, env vars লাগবে)

### 2.3 — Environment Variables সেট করুন
Railway Dashboard → আপনার Service → **Variables** tab:

| Variable Name       | Value                        |
|---------------------|------------------------------|
| `TWITTER_API_KEY`   | TwitterAPI.io API Key        |
| `TELEGRAM_BOT_TOKEN`| BotFather থেকে পাওয়া Token   |
| `TELEGRAM_CHAT_ID`  | আপনার Chat ID (number)       |
| `DATA_DIR`          | `/data`                      |

### 2.4 — Volume Mount করুন (Persistent Storage)
1. Railway Dashboard → আপনার Service → **Volumes** tab
2. **Add Volume** → Mount Path: `/data`
3. এটাই `seen_ids.json` সেভ করবে — restart-এ হারাবে না

---

## ⚙️ Step 3 — Keywords সেট করুন

`keywords.txt` ফাইল এডিট করুন:
```
bitcoin price
#ethereum
AI tools
your keyword here
```
- একলাইনে একটি keyword
- `#` দিয়ে শুরু হলে সেটি hashtag হিসেবে সার্চ হবে
- `#` দিয়ে comment করতে চাইলে `# এটা কমেন্ট` (space দিয়ে)

---

## 📨 Telegram Alert Format

```
🔔 New Tweet Found!
━━━━━━━━━━━━━━━━━━
👤 User: @username
🔑 Keyword: bitcoin price
📝 Tweet:
Bitcoin just hit 100k! This is the moment...

🔗 View Tweet (ক্লিক করলে সরাসরি যাবে)
⏰ 2026-04-14 10:32 UTC
```

---

## 🔧 Local Test (Optional)

```bash
pip install -r requirements.txt

# Windows
set TWITTER_API_KEY=your_key
set TELEGRAM_BOT_TOKEN=your_token
set TELEGRAM_CHAT_ID=your_chat_id
set DATA_DIR=./data

# Linux/Mac
export TWITTER_API_KEY=your_key
export TELEGRAM_BOT_TOKEN=your_token
export TELEGRAM_CHAT_ID=your_chat_id
export DATA_DIR=./data

python main.py
```

---

## 📊 Rate Limit সম্পর্কে

| Plan              | Requests/month | Keywords (5 min) |
|-------------------|---------------|-----------------|
| TwitterAPI.io Free | ~100          | ২-৩টি কীওয়ার্ড |
| Basic ($9/mo)     | 15,000        | ১০-১৫টি        |
| Pro ($49/mo)      | 100,000       | ৫০+ টি          |

> **টিপস:** কম keywords রাখুন, বেশি specific করুন → cost কম, result ভালো

---

## ❓ Troubleshooting

| সমস্যা | সমাধান |
|--------|--------|
| Alert আসছে না | Chat ID ঠিক আছে কিনা চেক করুন |
| API Error 401 | TwitterAPI.io Key ঠিক আছে কিনা দেখুন |
| Duplicate alerts | `/data` Volume mount হয়েছে কিনা দেখুন |
| Bot crash | Railway logs চেক করুন |
