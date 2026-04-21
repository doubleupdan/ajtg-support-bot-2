# AJTG VIP Support Bot — Setup Guide

## What you need before starting
- A Telegram bot token for the SUPPORT BOT (separate from @ajts_bot)
- Your Telegram user ID (message @userinfobot to get it)
- Your VIP group invite link (set it to never expire in group settings)
- Your LTI and Longhorn FX IB referral links

---

## Step 1 — Create a new Telegram bot

1. Message @BotFather on Telegram
2. Send /newbot
3. Name it something like "AJTG Support" or "AJ Trading Support"
4. Copy the token it gives you

---

## Step 2 — Get your Telegram user ID

1. Message @userinfobot on Telegram
2. It replies with your ID number (e.g. 123456789)
3. Copy that number — this is your ADMIN_ID

---

## Step 3 — Get your VIP invite link

1. Open your VIP Telegram group
2. Go to Group Settings → Invite Links
3. Create a new link → set it to never expire, unlimited uses
4. Copy the link (looks like https://t.me/+AbCdEfGhIjK)

---

## Step 4 — Deploy to Railway (free)

1. Go to https://railway.app and sign up with GitHub
2. Click "New Project" → "Deploy from GitHub repo"
3. Upload these 3 files to a new GitHub repo:
   - bot.py
   - requirements.txt
   - railway.toml
4. Connect that repo to Railway
5. Go to Variables tab and add:

   BOT_TOKEN    = (your support bot token from Step 1)
   ADMIN_ID     = (your user ID from Step 2)
   VIP_LINK     = (your invite link from Step 3)
   LTI_IB_LINK  = (your LTI referral link)
   LHX_IB_LINK  = (your Longhorn FX referral link)

6. Railway auto-deploys. Bot goes live in ~60 seconds.

---

## How it works day to day

### A new person wants to join:
1. They message your support bot /start
2. Bot sends them welcome message + both broker links
3. They sign up under your IB link and deposit
4. They send: /verify LTI-12345678
5. YOU get a notification with an Approve / Reject button
6. You click Approve → they instantly get the VIP invite link
7. You click Reject → they get a polite message explaining why

### Your admin commands:
- /pending       — see all pending applications
- /approve 12345 — approve by user ID
- /reject 12345  — reject by user ID
- /reject 12345 Account not found in LTI system — reject with reason

### What users can do:
- /start  — see welcome message and IB links
- /verify LTI-12345678 — submit their broker account ID
- /status — check if they've been approved yet
- Any other message gets forwarded to you directly

---

## Important notes

- The bot stores pending applications in a pending.json file
- Railway's free tier keeps the bot running 24/7
- If someone tries to share the VIP link, you can revoke and create a new one
- You can message any user back by replying through Telegram directly
