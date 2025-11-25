# Telegram Subscription Bot

A Telegram bot that manages paid subscriptions to a private group. Users send payment screenshots, admin approves/rejects them, and approved users receive one-time invite links.

## Features

- **Multiple payment methods** - Support for 4 payment options (CBE Birr, Tele Birr, M-Pesa, Crypto)
- **Bilingual payment instructions** - English and Amharic instructions for each payment method
- Payment proof submission via photo
- Admin approval/rejection system with inline buttons
- Automatic one-time invite link generation for new subscribers
- **Subscription renewal before expiry** - existing subscribers can renew and extend their subscription
- Subscription expiry tracking with SQLite database
- 3-day expiry reminders
- Automatic user removal on expiry
- Admin command to list all active subscribers

## Commands

### User Commands
- `/start` - Welcome message and payment method selection

### Admin Commands
- `/listsubs` - List all active subscribers
- `/addpayment <type> <details>` - Add a new payment method (type: cbe_birr, tele_birr, mpesa, crypto)
- `/listpayments` - List all payment methods
- `/editpayment <id> <new_details>` - Edit payment method details
- `/togglepayment <id>` - Enable/disable a payment method
- `/deletepayment <id>` - Delete a payment method

## Configuration

Set the following environment variables in Replit Secrets:

- `TELEGRAM_BOT_TOKEN` - Your bot token from BotFather (required)
- `ADMIN_ID` - Your Telegram user ID (default: 5679267738)
- `GROUP_ID` - Your private group ID (default: -1003238548319)
- `SUB_DAYS` - Subscription duration in days (default: 30)

## How It Works

### New Subscription
1. User starts the bot with `/start`
2. Bot displays available payment methods with inline buttons
3. User selects a payment method and receives bilingual instructions
4. User sends payment screenshot to the bot
5. Bot forwards it to admin with Approve/Reject buttons (marked as 🆕 NEW)
6. Admin clicks Approve → bot creates one-time invite link
7. Bot sends invite link to user with expiry date
8. Subscription is tracked in SQLite database with payment method

### Renewal (Before Expiry)
1. Existing user selects a payment method
2. User sends payment screenshot to renew
3. Bot forwards it to admin showing current expiry date (marked as 🔄 RENEWAL)
4. Admin clicks Approve → subscription is extended by adding days to current expiry
5. User receives confirmation with new expiry date (no new invite link needed)

### Expiry Management
1. Bot sends reminder 3 days before expiry
2. On expiry, bot removes user from group and deletes subscription

## Setup

This bot is ready to run in Replit. Just add your `TELEGRAM_BOT_TOKEN` to Secrets and click Run!
