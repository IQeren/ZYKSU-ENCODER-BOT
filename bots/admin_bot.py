import time
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)
from config import ADMIN_CHAT_ID
from core import database as db
from core.helpers import user_tag


def _admin_only(fn):
    async def w(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.effective_chat.id != ADMIN_CHAT_ID:
            return
        return await fn(update, context)
    return w


@_admin_only
async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "admin commands:\n"
        "/ban_user <id>\n"
        "/unban_user <id>\n"
        "/sent_boardcast (then send content)\n"
        "/leaderboard\n"
        "/daily_leaderboard\n"
        "/status\n"
        "/total_user\n"
    )


@_admin_only
async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("usage: /ban_user <id>")
        return
    try:
        uid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("invalid id")
        return
    db.ban_user(uid)
    await update.message.reply_text(f"banned {uid}")


@_admin_only
async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("usage: /unban_user <id>")
        return
    try:
        uid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("invalid id")
        return
    db.unban_user(uid)
    await update.message.reply_text(f"unbanned {uid}")


@_admin_only
async def cmd_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["awaiting_broadcast"] = True
    await update.message.reply_text("send the content to broadcast.")


@_admin_only
async def cmd_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db.leaderboard(10)
    if not rows:
        await update.message.reply_text("no encodes yet.")
        return
    lines = [f"{i+1}. {user_tag(r[0], r[1], r[2])} — {r[3]}" for i, r in enumerate(rows)]
    await update.message.reply_text("TOP 10:\n" + "\n".join(lines))


@_admin_only
async def cmd_daily_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    since = int(time.time()) - 86400
    rows = db.leaderboard(10, since_ts=since)
    if not rows:
        await update.message.reply_text("no encodes in last 24h.")
        return
    lines = [f"{i+1}. {user_tag(r[0], r[1], r[2])} — {r[3]}" for i, r in enumerate(rows)]
    await update.message.reply_text("DAILY TOP 10:\n" + "\n".join(lines))


@_admin_only
async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tu = db.total_users()
    te = db.total_encodes()
    tools = db.tool_stats()
    tool_lines = "\n".join(f"  {t[0]}: {t[1]}" for t in tools) or "  none"
    await update.message.reply_text(
        f"total users: {tu}\ntotal encodes: {te}\n\ntools:\n{tool_lines}"
    )


@_admin_only
async def cmd_total_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db.all_users()
    if not rows:
        await update.message.reply_text("no users.")
        return
    out = []
    for i, r in enumerate(rows[:100]):
        out.append(f"{i+1}. {user_tag(r[0], r[1], r[2])} — {r[3]} encodes")
    header = f"total users: {len(rows)}\n\n"
    text = header + "\n".join(out)
    if len(rows) > 100:
        text += f"\n\n... and {len(rows)-100} more"
    if len(text) > 4000:
        for i in range(0, len(text), 4000):
            await update.message.reply_text(text[i:i+4000])
    else:
        await update.message.reply_text(text)


async def on_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return
    if context.user_data.get("awaiting_broadcast"):
        context.user_data["awaiting_broadcast"] = False
        rows = db.all_users()
        sent = 0
        failed = 0
        for r in rows:
            uid = r[0]
            try:
                msg = update.message
                if msg.text:
                    await context.bot.send_message(uid, msg.text)
                elif msg.photo:
                    await context.bot.send_photo(
                        uid, msg.photo[-1].file_id, caption=msg.caption or ""
                    )
                elif msg.video:
                    await context.bot.send_video(
                        uid, msg.video.file_id, caption=msg.caption or ""
                    )
                elif msg.document:
                    await context.bot.send_document(
                        uid, msg.document.file_id, caption=msg.caption or ""
                    )
                sent += 1
            except Exception:
                failed += 1
        await update.message.reply_text(
            f"broadcast done. sent: {sent}, failed: {failed}"
        )


def register(app: Application):
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("ban_user", cmd_ban))
    app.add_handler(CommandHandler("unban_user", cmd_unban))
    app.add_handler(CommandHandler("sent_boardcast", cmd_broadcast))
    app.add_handler(CommandHandler("leaderboard", cmd_leaderboard))
    app.add_handler(CommandHandler("daily_leaderboard", cmd_daily_leaderboard))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("total_user", cmd_total_user))
    app.add_handler(MessageHandler(
        (filters.TEXT | filters.PHOTO | filters.VIDEO | filters.Document.ALL)
        & ~filters.COMMAND,
        on_content,
    ))