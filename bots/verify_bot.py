from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes
)
from config import CHANNELS
from core.verification import check_joined
from core import database as db
from core.fonts import S, N, banner


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.add_user(user.id, user.username, user.first_name)
    missing = await check_joined(context.bot, user.id)
    if not missing:
        await update.message.reply_text(
            f"✅ {S('VERIFIED')}\n\n{N('OPEN ENCODER BOT AND PRESS /START')}"
        )
        return
    kb = []
    for ch in missing:
        kb.append([InlineKeyboardButton(
            f"📢 {S('JOIN ' + ch)}", url=f"https://t.me/{ch.lstrip('@')}"
        )])
    kb.append([InlineKeyboardButton(
        f"✅ {S('JOINED')}", callback_data="verify_check"
    )])
    await update.message.reply_text(
        f"🔒 {S('JOIN THESE CHANNELS')}\n\n{N('THEN PRESS JOINED')}",
        reply_markup=InlineKeyboardMarkup(kb),
    )


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    missing = await check_joined(context.bot, user.id)
    if missing:
        kb = []
        for ch in missing:
            kb.append([InlineKeyboardButton(
                f"📢 {S('JOIN ' + ch)}", url=f"https://t.me/{ch.lstrip('@')}"
            )])
        kb.append([InlineKeyboardButton(
            f"✅ {S('JOINED')}", callback_data="verify_check"
        )])
        await q.edit_message_text(
            f"🔒 {S('STILL NOT JOINED')}\n{N(', '.join(missing))}",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        return
    await q.edit_message_text(
        f"✅ {S('VERIFIED')}\n\n{N('OPEN ENCODER BOT AND PRESS /START')}"
    )


def register(app: Application):
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(on_callback, pattern="^verify_check$"))