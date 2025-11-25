# clear_updates.py
import asyncio
from telegram import Bot

TOKEN = "7954330775:AAGVCPXmptGZTnPYozY8Qz_AgqKbpCNIpU0"

async def main():
    bot = Bot(token=TOKEN)
    await bot.get_updates(offset=-1)  # ignores old updates
    print("Cleared old updates")

asyncio.run(main())
