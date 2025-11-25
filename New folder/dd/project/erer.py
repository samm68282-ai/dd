# add / merge with your existing bot.py (python-telegram-bot v21+)
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)
import sqlite3
from datetime import datetime, timedelta
import logging

# ===== CONFIG - change these =====
TOKEN = "7954330775:AAGVCPXmptGZTnPYozY8Qz_AgqKbpCNIpU0"         # <-- from BotFather
ADMIN_ID = 5679267738                  # <-- your own Telegram ID
GROUP_ID = -1003238548319      # <-- your private group ID
SUB_DAYS = 30                # subscription length in days
# ==================================

logging.basicConfig(level=logging.INFO)

# --- SQLite DB (persistent) ---
conn = sqlite3.connect("subs.db", check_same_thread=False)
c = conn.cursor()
c.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    expire_iso TEXT
)
""")
conn.commit()

# --- Helpers ---
def save_subscription(user_id: int, username: str, expire_dt: datetime):
    c.execute("INSERT OR REPLACE INTO users (user_id, username, expire_iso) VALUES (?, ?, ?)",
              (user_id, username, expire_dt.isoformat()))
    conn.commit()

def remove_subscription(user_id: int):
    c.execute("DELETE FROM users WHERE user_id=?", (user_id,))
    conn.commit()

def get_all_subs():
    c.execute("SELECT user_id, username, expire_iso FROM users")
    return c.fetchall()

# --- Handlers ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Welcome — send your payment screenshot to request access.")

# when user sends photo (payment proof)
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    photo = update.message.photo[-1].file_id

    # build approve/reject keyboard with user id encoded
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Approve", callback_data=f"approve_{user.id}"),
         InlineKeyboardButton("❌ Reject", callback_data=f"reject_{user.id}")]
    ])

    # forward photo to admin (with caption containing user info)
    caption = f"Payment proof from {user.full_name} (@{user.username or 'none'})\nUserID: {user.id}"
    await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo, caption=caption, reply_markup=kb)

    await update.message.reply_text("Payment proof received. Admin will verify and send the private link if approved.")

# admin presses approve/reject buttons
async def handle_approve_reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # security: only admin can press button
    if query.from_user.id != ADMIN_ID:
        await query.edit_message_caption(caption="⛔ You are not authorized to approve/reject.")
        return

    data = query.data  # e.g. "approve_123456"
    action, user_id_str = data.split("_", 1)
    user_id = int(user_id_str)

    if action == "approve":
        # create one-time invite link valid for short period (e.g., 24 hours)
        expire_for_invite = datetime.utcnow() + timedelta(hours=24)  # invite expiry
        try:
            invite = await context.bot.create_chat_invite_link(
                chat_id=GROUP_ID,
                member_limit=1,              # one-time use
                expire_date=expire_for_invite
            )
        except Exception as e:
            logging.exception("Failed to create invite link")
            await query.edit_message_caption(caption=f"Failed to create invite: {e}")
            return

        # subscription expiry (e.g., 30 days from now)
        expiry_dt = datetime.now() + timedelta(days=SUB_DAYS)
        save_subscription(user_id, None, expiry_dt)

        # send invite to user (private)
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    "✅ Payment approved!\n\n"
                    f"Join here (one-time use): {invite.invite_link}\n\n"
                    f"Your subscription is valid until {expiry_dt.strftime('%Y-%m-%d %H:%M')}"
                )
            )
        except Exception as e:
            logging.exception("Failed to send invite to user")
            await query.edit_message_caption(caption=f"Approved but could not send message to user: {e}")
            return

        await query.edit_message_caption(caption=f"✅ Approved for user {user_id}. Invite sent.")
    else:  # reject
        try:
            await context.bot.send_message(chat_id=user_id, text="❌ Payment rejected by admin. Please recheck and resend proof.")
        except Exception:
            pass
        await query.edit_message_caption(caption=f"❌ Rejected for user {user_id}.")

# periodic job: check expiry and send reminder or remove when expired
async def check_subscriptions(context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now()
    for user_id, username, expire_iso in get_all_subs():
        expire_dt = datetime.fromisoformat(expire_iso)
        days_left = (expire_dt - now).days

        # 3-day reminder
        if days_left == 3:
            try:
                await context.bot.send_message(chat_id=user_id, text="⚠️ Reminder: Your subscription expires in 3 days. Please renew.")
            except Exception:
                logging.info(f"Could not send reminder to {user_id}")

        # expired => remove access record (optionally remove from group)
        if now >= expire_dt:
            try:
                # optionally remove from group (unban then ban? here we try to kick)
                await context.bot.ban_chat_member(chat_id=GROUP_ID, user_id=user_id)
                await context.bot.unban_chat_member(chat_id=GROUP_ID, user_id=user_id)  # allow future rejoin via fresh invite
            except Exception:
                logging.info(f"Could not remove user {user_id} from group (maybe not present).")
            await context.bot.send_message(chat_id=user_id, text="❌ Your subscription has expired.")
            remove_subscription(user_id)

# --- App bootstrap (Windows/VSCode friendly) ---
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(handle_approve_reject, pattern="^(approve|reject)_"))

    # JobQueue: check every hour
    job_queue = app.job_queue
    job_queue.run_repeating(check_subscriptions, interval=3600, first=10)

    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
