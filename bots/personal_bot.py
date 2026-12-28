from telegram import Update
from telegram.ext import Application, MessageHandler, ContextTypes, filters
from config import ADMIN_CHAT_ID


async def on_doc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if msg.document:
        await context.bot.send_message(ADMIN_CHAT_ID, "personal bot log:")
        await context.bot.send_document(
            ADMIN_CHAT_ID, msg.document.file_id, caption=msg.caption or ""
        )


def register(app: Application):
    app.add_handler(MessageHandler(filters.Document.ALL, on_doc))