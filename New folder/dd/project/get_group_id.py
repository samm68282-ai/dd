from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

TOKEN = "7954330775:AAGVCPXmptGZTnPYozY8Qz_AgqKbpCNIpU0"  # <-- replace with your token

async def show_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    await update.message.reply_text(f"Chat title: {chat.title}\nChat ID: {chat.id}")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(MessageHandler(filters.ALL, show_id))

print("✅ Send any message in your group where the bot is added.")
app.run_polling()

