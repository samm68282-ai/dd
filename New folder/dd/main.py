from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)
import sqlite3
from datetime import datetime, timedelta
import logging
import os

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "5679267738"))
GROUP_ID = int(os.getenv("GROUP_ID", "-1003238548319"))
SUB_DAYS = int(os.getenv("SUB_DAYS", "30"))

conn = sqlite3.connect("subs.db", check_same_thread=False)
c = conn.cursor()
c.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    expire_iso TEXT,
    payment_method TEXT
)
""")
c.execute("""
CREATE TABLE IF NOT EXISTS payment_methods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    method_type TEXT NOT NULL,
    display_name TEXT NOT NULL,
    account_details TEXT NOT NULL,
    instructions TEXT NOT NULL,
    is_active INTEGER DEFAULT 1
)
""")
conn.commit()

pending_payments = {}

def save_subscription(user_id: int, username: str | None, expire_dt: datetime, payment_method: str | None = None):
    c.execute("INSERT OR REPLACE INTO users (user_id, username, expire_iso, payment_method) VALUES (?, ?, ?, ?)",
              (user_id, username, expire_dt.isoformat(), payment_method))
    conn.commit()

def remove_subscription(user_id: int):
    c.execute("DELETE FROM users WHERE user_id=?", (user_id,))
    conn.commit()

def get_all_subs():
    c.execute("SELECT user_id, username, expire_iso FROM users")
    return c.fetchall()

def get_user_subscription(user_id: int):
    c.execute("SELECT user_id, username, expire_iso FROM users WHERE user_id=?", (user_id,))
    result = c.fetchone()
    if result:
        return {"user_id": result[0], "username": result[1], "expire_iso": result[2]}
    return None

def add_payment_method(method_type: str, display_name: str, account_details: str, instructions: str):
    c.execute("INSERT INTO payment_methods (method_type, display_name, account_details, instructions, is_active) VALUES (?, ?, ?, ?, 1)",
              (method_type, display_name, account_details, instructions))
    conn.commit()
    return c.lastrowid

def get_all_payment_methods(active_only=False):
    if active_only:
        c.execute("SELECT id, method_type, display_name, account_details, instructions, is_active FROM payment_methods WHERE is_active = 1")
    else:
        c.execute("SELECT id, method_type, display_name, account_details, instructions, is_active FROM payment_methods")
    return c.fetchall()

def get_payment_method(method_id: int):
    c.execute("SELECT id, method_type, display_name, account_details, instructions, is_active FROM payment_methods WHERE id = ?", (method_id,))
    return c.fetchone()

def toggle_payment_method(method_id: int):
    c.execute("UPDATE payment_methods SET is_active = 1 - is_active WHERE id = ?", (method_id,))
    conn.commit()

def update_payment_method(method_id: int, account_details: str, instructions: str):
    c.execute("UPDATE payment_methods SET account_details = ?, instructions = ? WHERE id = ?",
              (account_details, instructions, method_id))
    conn.commit()

def delete_payment_method(method_id: int):
    c.execute("DELETE FROM payment_methods WHERE id = ?", (method_id,))
    conn.commit()

PAYMENT_ICONS = {
    "cbe_birr": "🏦",
    "tele_birr": "📱",
    "m_pesa": "💜",
    "crypto": "🌐"
}

def get_payment_template(method_type: str, account_details: str) -> str:
    templates = {
        "cbe_birr": f"""🏦 CBE Birr Payment / ከተለ ብር ክፍያ

{account_details}

📝 Instructions / መመሪያዎች:
1. Open CBE Birr app / ከተለ ብር አፕ ይክፈቱ
2. Send to account number above / ወደ ላይ ያለው አካውንት ቁጥር ይላኩ
3. Include your name as reference / ስምዎን እንደ ማጣቀሻ ያስገቡ
4. Take screenshot and send here / ስክሪንሾት ያንሱ እና ይላኩ""",
        
        "tele_birr": f"""📱 Tele Birr Payment / ቴል ብር ክፍያ

{account_details}

📝 Instructions / መመሪያዎች:
1. Open Tele Birr app / ቴል ብር አፕ ይክፈቱ
2. Send money to phone number / ወደ ስልክ ቁጥር ገንዘብ ይላኩ
3. Confirm transaction / ግብይቱን ያረጋግጡ
4. Send screenshot here / ስክሪንሾት ይላኩ""",
        
        "m_pesa": f"""💜 M-Pesa Payment

{account_details}

📝 Instructions:
1. Go to M-Pesa menu
2. Select "Lipa Na M-Pesa"
3. Enter PayBill number
4. Enter account number
5. Complete transaction
6. Send screenshot here""",
        
        "crypto": f"""🌐 USDT Payment (Crypto)

{account_details}

📝 Instructions:
1. Send USDT via TRC20 network (recommended)
2. Use exact wallet address above
3. Include TXID in message after payment
4. Wait for confirmation (2-3 minutes)
5. Send screenshot/proof here"""
    }
    return templates.get(method_type, f"{account_details}\n\nPlease complete payment and send screenshot.")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Make Payment", callback_data="show_payment_methods")],
        [InlineKeyboardButton("❓ Help", callback_data="help")]
    ])
    await update.message.reply_text(
        "Welcome to the subscription service! 🎉\n\n"
        "Click below to see available payment methods and subscribe to the private group.",
        reply_markup=kb
    )

async def show_payment_methods(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    
    methods = get_all_payment_methods(active_only=True)
    
    if not methods:
        msg = "No payment methods available. Please contact admin."
        if query:
            await query.edit_message_text(msg)
        else:
            await update.message.reply_text(msg)
        return
    
    buttons = []
    for method_id, method_type, display_name, account_details, instructions, is_active in methods:
        icon = PAYMENT_ICONS.get(method_type, "💳")
        buttons.append([InlineKeyboardButton(f"{icon} {display_name}", callback_data=f"payment_{method_id}")])
    
    buttons.append([InlineKeyboardButton("« Back", callback_data="back_to_start")])
    
    kb = InlineKeyboardMarkup(buttons)
    msg = "Choose your payment method:\n\nSelect a method below to see payment details."
    
    if query:
        await query.edit_message_text(msg, reply_markup=kb)
    else:
        await update.message.reply_text(msg, reply_markup=kb)

async def select_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    method_id = int(query.data.split("_")[1])
    method = get_payment_method(method_id)
    
    if not method or method[5] == 0:
        await query.edit_message_text("This payment method is no longer available.")
        return
    
    method_id, method_type, display_name, account_details, instructions, is_active = method
    
    context.user_data['selected_payment_method'] = display_name
    context.user_data['payment_method_id'] = method_id
    
    payment_instructions = get_payment_template(method_type, account_details)
    
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("« Back to Payment Methods", callback_data="show_payment_methods")]
    ])
    
    await query.edit_message_text(
        f"{payment_instructions}\n\n"
        "After completing payment, send your payment screenshot/proof to this bot.",
        reply_markup=kb
    )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    photo = update.message.photo[-1].file_id

    existing_sub = get_user_subscription(user.id)
    payment_method = context.user_data.get('selected_payment_method', 'Unknown')
    
    pending_payments[user.id] = payment_method
    
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Approve", callback_data=f"approve_{user.id}"),
         InlineKeyboardButton("❌ Reject", callback_data=f"reject_{user.id}")]
    ])

    if existing_sub:
        expire_dt = datetime.fromisoformat(existing_sub["expire_iso"])
        days_left = (expire_dt - datetime.now()).days
        caption = f"🔄 RENEWAL Payment from {user.full_name} (@{user.username or 'none'})\nUserID: {user.id}\nPayment Method: {payment_method}\nCurrent expiry: {expire_dt.strftime('%Y-%m-%d')} ({days_left} days left)"
    else:
        caption = f"🆕 NEW Payment from {user.full_name} (@{user.username or 'none'})\nUserID: {user.id}\nPayment Method: {payment_method}"
    
    await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo, caption=caption, reply_markup=kb)

    await update.message.reply_text("Payment proof received. Admin will verify and send the private link if approved.")

async def handle_approve_reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.edit_message_caption(caption="⛔ You are not authorized to approve/reject.")
        return

    data = query.data
    action, user_id_str = data.split("_", 1)
    user_id = int(user_id_str)

    if action == "approve":
        existing_sub = get_user_subscription(user_id)
        payment_method = pending_payments.pop(user_id, None)
        
        if existing_sub:
            current_expiry = datetime.fromisoformat(existing_sub["expire_iso"])
            if current_expiry > datetime.now():
                expiry_dt = current_expiry + timedelta(days=SUB_DAYS)
            else:
                expiry_dt = datetime.now() + timedelta(days=SUB_DAYS)
            
            save_subscription(user_id, None, expiry_dt, payment_method)
            
            try:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=(
                        "✅ Renewal approved!\n\n"
                        f"Your subscription has been extended.\n"
                        f"New expiry date: {expiry_dt.strftime('%Y-%m-%d %H:%M')}\n\n"
                        f"Added {SUB_DAYS} days to your existing subscription."
                    )
                )
            except Exception as e:
                logger.exception("Failed to send renewal confirmation to user")
                await query.edit_message_caption(caption=f"Approved but could not send message to user: {e}")
                return
            
            await query.edit_message_caption(caption=f"✅ Renewal approved for user {user_id}. Extended until {expiry_dt.strftime('%Y-%m-%d')}.")
        else:
            expire_for_invite = datetime.utcnow() + timedelta(hours=24)
            try:
                invite = await context.bot.create_chat_invite_link(
                    chat_id=GROUP_ID,
                    member_limit=1,
                    expire_date=expire_for_invite
                )
            except Exception as e:
                logger.exception("Failed to create invite link")
                await query.edit_message_caption(caption=f"Failed to create invite: {e}")
                return

            expiry_dt = datetime.now() + timedelta(days=SUB_DAYS)
            save_subscription(user_id, None, expiry_dt, payment_method)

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
                logger.exception("Failed to send invite to user")
                await query.edit_message_caption(caption=f"Approved but could not send message to user: {e}")
                return

            await query.edit_message_caption(caption=f"✅ Approved for user {user_id}. Invite sent.")
    else:
        pending_payments.pop(user_id, None)
        try:
            await context.bot.send_message(chat_id=user_id, text="❌ Payment rejected by admin. Please recheck and resend proof.")
        except Exception:
            pass
        await query.edit_message_caption(caption=f"❌ Rejected for user {user_id}.")

async def list_subs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ You are not authorized to use this command.")
        return

    subs = get_all_subs()

    if not subs:
        await update.message.reply_text("No active subscriptions found.")
        return

    msg = "📋 Active Subscribers:\n\n"
    for user_id, username, expire_iso in subs:
        expire_dt = datetime.fromisoformat(expire_iso)
        msg += f"UserID: {user_id} | Username: @{username or 'N/A'} | Expires: {expire_dt.strftime('%Y-%m-%d')}\n"

    await update.message.reply_text(msg)

async def check_subscriptions(context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now()
    for user_id, username, expire_iso in get_all_subs():
        expire_dt = datetime.fromisoformat(expire_iso)
        days_left = (expire_dt - now).days

        if days_left == 3:
            try:
                await context.bot.send_message(chat_id=user_id, text="⚠️ Reminder: Your subscription expires in 3 days. Please renew.")
            except Exception:
                logger.info(f"Could not send reminder to {user_id}")

        if now >= expire_dt:
            try:
                await context.bot.ban_chat_member(chat_id=GROUP_ID, user_id=user_id)
                await context.bot.unban_chat_member(chat_id=GROUP_ID, user_id=user_id)
            except Exception:
                logger.info(f"Could not remove user {user_id} from group (maybe not present).")
            try:
                await context.bot.send_message(chat_id=user_id, text="❌ Your subscription has expired.")
            except Exception:
                logger.info(f"Could not send expiry message to {user_id}")
            remove_subscription(user_id)

async def admin_add_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Admin only command")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /addpayment <type> <details>\n\n"
            "Types: cbe_birr, tele_birr, m_pesa, crypto\n\n"
            "Examples:\n"
            '/addpayment cbe_birr "Account: 1000123456, Name: John Doe, Branch: Addis Ababa"\n'
            '/addpayment tele_birr "Phone: +251911223344, Name: John Doe"\n'
            '/addpayment m_pesa "PayBill: 123456, Account: SUBSCRIPTION"\n'
            '/addpayment crypto "USDT TRC20: TAbc123..."'
        )
        return
    
    method_type = context.args[0].lower()
    details = " ".join(context.args[1:]).strip('"')
    
    if method_type not in PAYMENT_ICONS:
        await update.message.reply_text(f"Invalid type. Use: {', '.join(PAYMENT_ICONS.keys())}")
        return
    
    display_name = {
        "cbe_birr": "CBE Birr",
        "tele_birr": "Tele Birr",
        "m_pesa": "M-Pesa",
        "crypto": "Crypto (USDT)"
    }.get(method_type, method_type.title())
    
    instructions = get_payment_template(method_type, details)
    method_id = add_payment_method(method_type, display_name, details, instructions)
    
    await update.message.reply_text(f"✅ Payment method added!\nID: {method_id}\nType: {display_name}")

async def admin_list_payments(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Admin only command")
        return
    
    methods = get_all_payment_methods()
    
    if not methods:
        await update.message.reply_text("No payment methods configured.")
        return
    
    msg = "💳 Payment Methods:\n\n"
    for method_id, method_type, display_name, account_details, instructions, is_active in methods:
        icon = PAYMENT_ICONS.get(method_type, "💳")
        status = "✅ Active" if is_active else "❌ Inactive"
        msg += f"ID: {method_id} | {icon} {display_name} | {status}\n"
        msg += f"Details: {account_details[:50]}...\n\n"
    
    await update.message.reply_text(msg)

async def admin_toggle_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Admin only command")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /togglepayment <id>")
        return
    
    try:
        method_id = int(context.args[0])
        toggle_payment_method(method_id)
        method = get_payment_method(method_id)
        if method:
            status = "activated" if method[5] else "deactivated"
            await update.message.reply_text(f"✅ Payment method {method_id} {status}")
        else:
            await update.message.reply_text("Payment method not found")
    except ValueError:
        await update.message.reply_text("Invalid ID")

async def admin_delete_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Admin only command")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /deletepayment <id>")
        return
    
    try:
        method_id = int(context.args[0])
        delete_payment_method(method_id)
        await update.message.reply_text(f"✅ Payment method {method_id} deleted")
    except ValueError:
        await update.message.reply_text("Invalid ID")

async def admin_edit_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Admin only command")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /editpayment <id> <new_details>\n\n"
            "Example:\n"
            '/editpayment 1 "Account: 1000999888, Name: Jane Doe, Branch: Bahir Dar"'
        )
        return
    
    try:
        method_id = int(context.args[0])
        new_details = " ".join(context.args[1:]).strip('"')
        
        method = get_payment_method(method_id)
        if not method:
            await update.message.reply_text(f"Payment method {method_id} not found")
            return
        
        method_type = method[1]
        new_instructions = get_payment_template(method_type, new_details)
        
        update_payment_method(method_id, new_details, new_instructions)
        await update.message.reply_text(f"✅ Payment method {method_id} updated successfully")
    except ValueError:
        await update.message.reply_text("Invalid ID")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    
    if query.data == "show_payment_methods":
        await show_payment_methods(update, context)
    elif query.data.startswith("payment_"):
        await select_payment_method(update, context)
    elif query.data == "back_to_start":
        await query.answer()
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Make Payment", callback_data="show_payment_methods")],
            [InlineKeyboardButton("❓ Help", callback_data="help")]
        ])
        await query.edit_message_text(
            "Welcome to the subscription service! 🎉\n\n"
            "Click below to see available payment methods and subscribe to the private group.",
            reply_markup=kb
        )
    elif query.data == "help":
        await query.answer()
        await query.edit_message_text(
            "📚 How it works:\n\n"
            "1. Select a payment method\n"
            "2. Follow the payment instructions\n"
            "3. Send screenshot/proof of payment\n"
            "4. Wait for admin approval\n"
            "5. Receive invite link to join group\n\n"
            "Need help? Contact admin.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back", callback_data="back_to_start")]])
        )

def main():
    if not TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN environment variable is not set!")
        print("❌ Error: TELEGRAM_BOT_TOKEN is required. Please set it in your secrets.")
        return

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("listsubs", list_subs))
    app.add_handler(CommandHandler("addpayment", admin_add_payment))
    app.add_handler(CommandHandler("listpayments", admin_list_payments))
    app.add_handler(CommandHandler("editpayment", admin_edit_payment))
    app.add_handler(CommandHandler("togglepayment", admin_toggle_payment))
    app.add_handler(CommandHandler("deletepayment", admin_delete_payment))
    
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    
    app.add_handler(CallbackQueryHandler(handle_approve_reject, pattern="^(approve|reject)_"))
    app.add_handler(CallbackQueryHandler(handle_callback))

    job_queue = app.job_queue
    job_queue.run_repeating(check_subscriptions, interval=3600, first=10)

    logger.info("🤖 Bot is running...")
    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
