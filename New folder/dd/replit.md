# Telegram Subscription Bot

## Overview
This is a Telegram bot for managing paid subscriptions to a private group. Originally imported from GitHub, it has been configured to run in the Replit environment.

## Project Structure
- `main.py` - Main bot application with all handlers and subscription logic
- `project/` - Original source files from GitHub import
  - `bot.py`, `erer.py` - Original bot implementations (kept for reference)
  - `clear_updates.py` - Utility to clear old Telegram updates
  - `get_group_id.py` - Utility to get Telegram group IDs
- `subs.db` - SQLite database storing subscription data
- `requirements.txt` - Python dependencies (python-telegram-bot)

## Recent Changes (November 8, 2025)
- Imported project from GitHub
- Consolidated code from multiple files into `main.py`
- Configured environment to use secure environment variables instead of hardcoded credentials
- Set up Python 3.11 environment
- Installed python-telegram-bot library with job-queue support
- Created workflow to run the bot
- Added .gitignore for Python projects
- Added README.md with usage instructions
- **Added renewal feature**: Existing subscribers can now renew before expiry, extending their subscription from the current expiry date instead of getting kicked out
- Bot now distinguishes between new subscriptions (🆕) and renewals (🔄) in admin notifications
- **Implemented payment methods system**: 
  - Support for 4 payment methods (CBE Birr, Tele Birr, M-Pesa, Crypto)
  - Bilingual payment instructions (English/Amharic)
  - Admin commands to manage payment methods (/addpayment, /listpayments, /editpayment, /togglepayment, /deletepayment)
  - Payment method selection via inline keyboard
  - Payment method tracking in database (users and payment_methods tables)
  - Payment method persistence through approval workflow using pending_payments cache

## Configuration
The bot requires these environment variables:
- `TELEGRAM_BOT_TOKEN` (required) - Bot token from BotFather
- `ADMIN_ID` (optional) - Telegram user ID of admin
- `GROUP_ID` (optional) - Private group ID
- `SUB_DAYS` (optional) - Subscription duration in days

## User Preferences
None specified yet.

## Architecture
- Backend: Python 3.11 with python-telegram-bot library
- Database: SQLite (local file-based) with two tables:
  - `users` table: Tracks subscriptions with user_id, expiry date, and payment method used
  - `payment_methods` table: Stores configured payment methods with type, details, instructions, and enabled status
- In-memory cache: `pending_payments` dictionary to persist payment method selection during approval workflow
- Deployment: Console application (Telegram bot, no web interface)
- The bot runs continuously and polls for Telegram updates
