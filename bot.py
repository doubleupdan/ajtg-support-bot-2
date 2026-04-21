"""
AJTG VIP Support Bot
━━━━━━━━━━━━━━━━━━━━
Handles VIP channel access requests.
Users must sign up under the LTI IB link and deposit before getting access.

Flow:
  1. User sends /start → gets welcome + IB link
  2. User submits their broker account ID with /verify <account_id>
  3. Admin gets notified in the admin chat
  4. Admin types /approve <user_id> or /reject <user_id>
  5. Bot sends the VIP invite link or rejection message
"""

import os
import json
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)

# ── Config (set via environment variables) ──────────────────────────
BOT_TOKEN    = os.environ["BOT_TOKEN"]          # Support bot token
ADMIN_ID     = int(os.environ["ADMIN_ID"])       # Your Telegram user ID
VIP_LINK     = os.environ["VIP_LINK"]            # VIP group invite link (t.me/+xxx)
LTI_IB_LINK  = os.environ.get("LTI_IB_LINK",  "https://ltibroker.com/?ref=YOURCODE")
LHX_IB_LINK  = os.environ.get("LHX_IB_LINK",  "https://longhorn.com/?ref=YOURCODE")

# ── Logging ──────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── Pending verification store (in-memory, survives restarts via JSON) ─
STORE_FILE = "pending.json"

def load_pending():
    try:
        with open(STORE_FILE) as f:
            return json.load(f)
    except Exception:
        return {}

def save_pending(data):
    with open(STORE_FILE, "w") as f:
        json.dump(data, f, indent=2)

pending = load_pending()  # { "user_id": { "username", "name", "account_id", "broker", "ts" } }


# ═══════════════════════════════════════════════════════════════════════
# USER COMMANDS
# ═══════════════════════════════════════════════════════════════════════

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Welcome message + IB links."""
    user = update.effective_user
    name = user.first_name or "Trader"

    text = (
        f"👋 *Welcome, {name}!*\n\n"
        "You're one step away from joining *AJTG VIP Signals* — "
        "where we share live trade alerts on Gold and Forex pairs using "
        "Smart Money Concepts.\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "✅ *How to get FREE VIP access:*\n\n"
        "1️⃣ *Sign up with one of our partner brokers* using the link below\n"
        "2️⃣ *Make a deposit* (any amount to activate your account)\n"
        "3️⃣ *Send us your broker account ID* using:\n"
        "   `/verify <your_account_id>`\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🏦 *Partner Brokers:*\n\n"
        f"🔹 *London Trading Index (LTI)*\n{LTI_IB_LINK}\n\n"
        f"🔹 *Longhorn FX*\n{LHX_IB_LINK}\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "_Signals are 100% free — you just need to trade through one of our brokers._\n\n"
        "❓ Questions? Just message here and we'll get back to you!"
    )

    keyboard = [
        [InlineKeyboardButton("🏦 Open LTI Account", url=LTI_IB_LINK)],
        [InlineKeyboardButton("🏦 Open Longhorn FX Account", url=LHX_IB_LINK)],
        [InlineKeyboardButton("✅ I've signed up — submit account ID", callback_data="how_to_verify")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=reply_markup)


async def how_to_verify_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Button press — explain how to submit account ID."""
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(
        "📋 *How to submit your account ID:*\n\n"
        "Type: `/verify YOUR_ACCOUNT_ID`\n\n"
        "For example:\n"
        "`/verify LTI-12345678`\n\n"
        "We'll verify your account and send you the VIP invite link within 24 hours. ✅",
        parse_mode="Markdown"
    )


async def verify(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """User submits their broker account ID for verification."""
    user = update.effective_user
    uid  = str(user.id)

    if not ctx.args:
        await update.message.reply_text(
            "⚠️ Please include your account ID.\n\n"
            "Example: `/verify LTI-12345678`",
            parse_mode="Markdown"
        )
        return

    account_id = " ".join(ctx.args).strip()

    # Check if already approved
    if uid in pending and pending[uid].get("status") == "approved":
        await update.message.reply_text(
            "✅ You're already verified! Check your DMs for the VIP link."
        )
        return

    # Store submission
    pending[uid] = {
        "user_id":    uid,
        "username":   user.username or "—",
        "name":       user.full_name,
        "account_id": account_id,
        "status":     "pending",
        "ts":         datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    save_pending(pending)

    # Confirm to user
    await update.message.reply_text(
        f"✅ *Submission received!*\n\n"
        f"📋 Account ID: `{account_id}`\n\n"
        "We'll verify your account and send you the VIP invite link within 24 hours.\n\n"
        "_If you have any questions, just message here._",
        parse_mode="Markdown"
    )

    # Notify admin
    admin_msg = (
        f"🔔 *NEW VIP VERIFICATION REQUEST*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Name:       {user.full_name}\n"
        f"🆔 Username:   @{user.username or '—'}\n"
        f"📱 User ID:    `{uid}`\n"
        f"🏦 Account ID: `{account_id}`\n"
        f"🕐 Time:       {pending[uid]['ts']}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"✅ Approve: `/approve {uid}`\n"
        f"❌ Reject:  `/reject {uid}`"
    )
    keyboard = [
        [
            InlineKeyboardButton(f"✅ Approve", callback_data=f"approve_{uid}"),
            InlineKeyboardButton(f"❌ Reject",  callback_data=f"reject_{uid}"),
        ]
    ]
    await ctx.bot.send_message(
        ADMIN_ID, admin_msg,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """User checks their verification status."""
    uid = str(update.effective_user.id)
    if uid not in pending:
        await update.message.reply_text(
            "ℹ️ No submission found.\n\nUse `/verify <account_id>` to apply for VIP access.",
            parse_mode="Markdown"
        )
        return
    rec = pending[uid]
    status_text = {
        "pending":  "⏳ Pending review",
        "approved": "✅ Approved",
        "rejected": "❌ Rejected"
    }.get(rec["status"], rec["status"])
    await update.message.reply_text(
        f"📋 *Your verification status:*\n\n"
        f"Account ID: `{rec['account_id']}`\n"
        f"Status: {status_text}\n"
        f"Submitted: {rec['ts']}",
        parse_mode="Markdown"
    )


# ═══════════════════════════════════════════════════════════════════════
# ADMIN COMMANDS
# ═══════════════════════════════════════════════════════════════════════

async def approve(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin approves a user — sends them the VIP invite link."""
    if update.effective_user.id != ADMIN_ID:
        return

    if not ctx.args:
        await update.message.reply_text("Usage: `/approve <user_id>`", parse_mode="Markdown")
        return

    target_uid = ctx.args[0].strip()
    await _do_approve(ctx, target_uid, update.message)


async def reject(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin rejects a user with an optional reason."""
    if update.effective_user.id != ADMIN_ID:
        return

    if not ctx.args:
        await update.message.reply_text("Usage: `/reject <user_id> [reason]`", parse_mode="Markdown")
        return

    target_uid = ctx.args[0].strip()
    reason = " ".join(ctx.args[1:]) if len(ctx.args) > 1 else ""
    await _do_reject(ctx, target_uid, reason, update.message)


async def list_pending(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin lists all pending verifications."""
    if update.effective_user.id != ADMIN_ID:
        return

    items = [v for v in pending.values() if v.get("status") == "pending"]
    if not items:
        await update.message.reply_text("✅ No pending verifications.")
        return

    lines = [f"📋 *Pending verifications ({len(items)}):*\n"]
    for r in items:
        lines.append(
            f"• {r['name']} (@{r['username']}) | ID: `{r['user_id']}`\n"
            f"  Account: `{r['account_id']}` | {r['ts']}\n"
            f"  `/approve {r['user_id']}` or `/reject {r['user_id']}`\n"
        )
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


# ═══════════════════════════════════════════════════════════════════════
# INLINE BUTTON HANDLERS (admin approve/reject via button)
# ═══════════════════════════════════════════════════════════════════════

async def button_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.answer("Not authorized.", show_alert=True)
        return

    data = query.data
    if data.startswith("approve_"):
        uid = data.replace("approve_", "")
        await _do_approve(ctx, uid, query.message)
    elif data.startswith("reject_"):
        uid = data.replace("reject_", "")
        await _do_reject(ctx, uid, "", query.message)
    elif data == "how_to_verify":
        await query.message.reply_text(
            "Type: `/verify YOUR_ACCOUNT_ID`\nExample: `/verify LTI-12345678`",
            parse_mode="Markdown"
        )


# ═══════════════════════════════════════════════════════════════════════
# SHARED APPROVAL / REJECTION LOGIC
# ═══════════════════════════════════════════════════════════════════════

async def _do_approve(ctx, uid: str, reply_to):
    if uid not in pending:
        await reply_to.reply_text(f"⚠️ User `{uid}` not found in pending list.", parse_mode="Markdown")
        return

    rec = pending[uid]
    rec["status"] = "approved"
    save_pending(pending)

    # Send VIP link to user
    try:
        await ctx.bot.send_message(
            int(uid),
            f"🎉 *You're approved!*\n\n"
            f"Welcome to *AJTG VIP Signals* 🔥\n\n"
            f"Here is your exclusive invite link:\n\n"
            f"🔗 {VIP_LINK}\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"_This link is for you only — please do not share it._\n\n"
            f"Let's get these pips! 💰📈",
            parse_mode="Markdown"
        )
        await reply_to.reply_text(
            f"✅ Approved {rec['name']} (@{rec['username']}) — VIP link sent.",
            parse_mode="Markdown"
        )
    except Exception as e:
        await reply_to.reply_text(f"⚠️ Could not message user: {e}")


async def _do_reject(ctx, uid: str, reason: str, reply_to):
    if uid not in pending:
        await reply_to.reply_text(f"⚠️ User `{uid}` not found.", parse_mode="Markdown")
        return

    rec = pending[uid]
    rec["status"] = "rejected"
    save_pending(pending)

    reason_line = f"\n\n*Reason:* {reason}" if reason else ""
    try:
        await ctx.bot.send_message(
            int(uid),
            f"❌ *Verification unsuccessful*\n\n"
            f"We were unable to verify your account `{rec['account_id']}`.{reason_line}\n\n"
            f"Please make sure you:\n"
            f"• Signed up using one of our IB links\n"
            f"• Made a deposit to activate your account\n"
            f"• Submitted the correct account ID\n\n"
            f"If you need help, just reply here. 🙏",
            parse_mode="Markdown"
        )
        await reply_to.reply_text(
            f"❌ Rejected {rec['name']} (@{rec['username']}).",
            parse_mode="Markdown"
        )
    except Exception as e:
        await reply_to.reply_text(f"⚠️ Could not message user: {e}")


# ═══════════════════════════════════════════════════════════════════════
# FALLBACK — relay unknown messages to admin
# ═══════════════════════════════════════════════════════════════════════

async def relay_to_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Forward any free-text message to admin so you can respond manually."""
    user = update.effective_user
    if user.id == ADMIN_ID:
        return  # don't relay admin messages back to themselves

    text = update.message.text or "[non-text message]"
    await ctx.bot.send_message(
        ADMIN_ID,
        f"💬 *Message from* {user.full_name} (@{user.username or '—'}) `{user.id}`:\n\n{text}",
        parse_mode="Markdown"
    )
    # Auto-reply so user knows it was received
    await update.message.reply_text(
        "✅ Message received! We'll get back to you shortly. 🙏"
    )


# ═══════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # User commands
    app.add_handler(CommandHandler("start",  start))
    app.add_handler(CommandHandler("verify", verify))
    app.add_handler(CommandHandler("status", status))

    # Admin commands
    app.add_handler(CommandHandler("approve", approve))
    app.add_handler(CommandHandler("reject",  reject))
    app.add_handler(CommandHandler("pending", list_pending))

    # Button callbacks
    app.add_handler(CallbackQueryHandler(button_callback))

    # Free text relay
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, relay_to_admin))

    logger.info("🤖 AJTG Support Bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
