from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
import datetime

# ===== CONFIG =====
TOKEN = "7954330775:AAGVCPXmptGZTnPYozY8Qz_AgqKbpCNIpU0"         # <-- from BotFather
ADMIN_ID = 5679267738                  # <-- your own Telegram ID
GROUP_ID = -1003238548319             # <-- your private group ID
SUBSCRIPTION_DAYS = 30

# Users database (in-memory for example; can be replaced with a file/db)
users = {}  # format: {user_id: {"expiry": datetime, "paid": bool}}

# ===== HANDLERS =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome! Send your payment screenshot to get access to the private group."
    )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    if user_id in users and users[user_id]["paid"]:
        await update.message.reply_text("You already have access.")
        return

    # Ask admin to approve
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("Approve ✅", callback_data=f"approve_{user_id}")]]
    )
    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=f"Payment proof from {update.message.from_user.first_name} ({user_id})",
        reply_markup=keyboard
    )
    await update.message.reply_text("Payment received. Waiting for admin approval.")

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = int(query.data.split("_")[1])

    # Give access
    expiry_date = datetime.datetime.now() + datetime.timedelta(days=30)
    users[user_id] = {"expiry": expiry_date, "paid": True}

    # Send invite link
    invite_link = await context.bot.create_chat_invite_link(
        chat_id=GROUP_ID,
        member_limit=1,  # one-time use
        name="One-Time Access"
    )
    await context.bot.send_message(
        chat_id=user_id,
        text=f"✅ Payment approved! Here is your one-time group link:\n{invite_link.invite_link}\n"
             f"Expires on: {expiry_date.strftime('%Y-%m-%d %H:%M')}"
    )
    await query.edit_message_caption(f"Payment approved for user {user_id}")

# ===== JOBS =====
async def check_expiry(context: ContextTypes.DEFAULT_TYPE):
    now = datetime.datetime.now()
    for user_id, info in list(users.items()):
        if info["expiry"] - now <= datetime.timedelta(days=3) and info["paid"]:
            # Reminder 3 days before expiry
            await context.bot.send_message(
                chat_id=user_id,
                text=f"⚠️ Your subscription will expire in 3 days!"
            )
        if now >= info["expiry"]:
            # Expired
            await context.bot.send_message(
                chat_id=user_id,
                text="❌ Your subscription has expired."
            )
            users.pop(user_id)

# ===== MAIN BOT =====
def main():
    # 1️⃣ Create bot
    app = ApplicationBuilder().token(TOKEN).build()

    # 2️⃣ Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(approve, pattern="^approve_"))

    # 3️⃣ JobQueue for expiry checks
    job_queue = app.job_queue
    job_queue.run_repeating(check_expiry, interval=3600, first=10)  # every 1 hour

    # 4️⃣ Start bot
    print("🤖 Bot is running...")
    app.run_polling()
async def list_subs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Check if user is the admin
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ You are not authorized to use this command.")
        return

    # Fetch all subscriptions from your database
    subs = get_all_subs()  # <-- your existing function that returns [(user_id, username, expiry_date), ...]

    if not subs:
        await update.message.reply_text("No active subscriptions found.")
        return

    # Build a message to send
    msg = "📋 Active Subscribers:\n\n"
    for user_id, username, expire_iso in subs:
        expire_dt = datetime.fromisoformat(expire_iso)
        msg += f"UserID: {user_id} | Username: @{username} | Expires: {expire_dt.strftime('%Y-%m-%d')}\n"

    await update.message.reply_text(msg)

# ===== RUN =====
if __name__ == "__main__":
    main()



