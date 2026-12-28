import io
import os
import tempfile
import time

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

from config import (
    CHANNELS, DEV_HANDLE, CHANNEL_HANDLE, GC_HANDLE,
    ADMIN_BOT_TOKEN, PERSONAL_BOT_TOKEN, ADMIN_CHAT_ID
)
from core import database as db
from core.verification import check_joined
from core.helpers import count_lines_bytes, user_tag
from core.encoders import TOOLS
from core.fonts import S, N, banner


async def _send_or_edit(update, context, text, reply_markup=None):
    q = update.callback_query
    if q:
        try:
            await q.message.delete()
        except Exception:
            pass
    try:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=text,
            reply_markup=reply_markup,
        )
    except Exception:
        pass


async def _gate(update, context):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.effective_message.reply_text("⛔ " + S("YOU ARE BANNED"))
        return False
    missing = await check_joined(context.bot, user.id)
    if missing:
        kb = []
        for ch in missing:
            kb.append([InlineKeyboardButton(
                f"📢 {S('JOIN ' + ch)}", url=f"https://t.me/{ch.lstrip('@')}"
            )])
        kb.append([InlineKeyboardButton(
            f"✅ {S('JOINED')}", callback_data="gate_check"
        )])
        await update.effective_message.reply_text(
            f"🔒 {S('JOIN THESE CHANNELS FIRST')}\n\n{N('THEN PRESS JOINED')}",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        return False
    return True


def main_menu():
    kb = [
        [
            InlineKeyboardButton("🔐 " + S("ENCODE"), callback_data="menu_encode"),
            InlineKeyboardButton("📊 " + S("STATUS"), callback_data="menu_status"),
        ],
        [
            InlineKeyboardButton("✉️ " + S("TEXT ADMIN"), callback_data="menu_admin"),
            InlineKeyboardButton("📖 " + S("HOW TO USE"), callback_data="menu_howto"),
        ],
        [
            InlineKeyboardButton(
                "📢 " + S("CHANNEL"),
                url=f"https://t.me/{CHANNEL_HANDLE.lstrip('@')}",
            ),
            InlineKeyboardButton(
                "👨‍💻 " + S("DEVELOPER"),
                url=f"https://t.me/{DEV_HANDLE.lstrip('@')}",
            ),
        ],
    ]
    return InlineKeyboardMarkup(kb)


def back_menu():
    kb = [[InlineKeyboardButton("🔙 " + S("BACK"), callback_data="back_home")]]
    return InlineKeyboardMarkup(kb)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.add_user(user.id, user.username, user.first_name)
    if not await _gate(update, context):
        return

    photos = await context.bot.get_user_profile_photos(user.id, limit=1)
    caption = f"{banner()}\n\n👋 {N('WELCOME')}, {N(user.first_name or 'USER')}!"
    if photos.total_count > 0:
        await update.message.reply_photo(
            photo=photos.photos[0][0].file_id,
            caption=caption,
            reply_markup=main_menu(),
        )
    else:
        await update.message.reply_text(caption, reply_markup=main_menu())


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    user = q.from_user
    db.add_user(user.id, user.username, user.first_name)

    if data == "back_home":
        await _send_or_edit(
            update, context,
            f"{banner()}\n\n{N('CHOOSE AN OPTION')}",
            reply_markup=main_menu(),
        )
        return

    if data == "gate_check":
        missing = await check_joined(context.bot, user.id)
        if missing:
            kb = []
            for ch in missing:
                kb.append([InlineKeyboardButton(
                    f"📢 {S('JOIN ' + ch)}", url=f"https://t.me/{ch.lstrip('@')}"
                )])
            kb.append([InlineKeyboardButton(
                f"✅ {S('JOINED')}", callback_data="gate_check"
            )])
            await _send_or_edit(
                update, context,
                f"🔒 {S('STILL NOT JOINED')}\n{N(', '.join(missing))}",
                reply_markup=InlineKeyboardMarkup(kb),
            )
            return
        await _send_or_edit(
            update, context,
            f"{banner()}\n\n{N('CHOOSE AN OPTION')}",
            reply_markup=main_menu(),
        )
        return

    if data == "menu_encode":
        context.user_data["awaiting_file"] = True
        await _send_or_edit(
            update, context,
            f"📤 {S('SEND YOUR PYTHON FILE')}\n\n{N('WAITING FOR FILE...')}",
            reply_markup=back_menu(),
        )
        return

    if data == "menu_status":
        rows = db.all_users()
        me = next((r for r in rows if r[0] == user.id), None)
        total_mine = me[3] if me else 0
        total_all = db.total_encodes()
        today_start = int(time.time()) - 86400
        today_mine = db.user_encodes_since(user.id, today_start)
        today_all = db.encodes_since(today_start)
        name = user.first_name or "USER"
        uname = f"@{user.username}" if user.username else "—"
        await _send_or_edit(
            update, context,
            f"📊 {S('STATUS')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 {S('NAME')}: {N(name)}\n"
            f"🆔 {S('USER ID')}: {user.id}\n"
            f"🏷 {S('USERNAME')}: {uname}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📦 {N('YOUR ENCODES')}: {N(str(total_mine))}\n"
            f"🌐 {N('TOTAL ENCODES')}: {N(str(total_all))}\n"
            f"📅 {N('TODAY YOURS')}: {N(str(today_mine))}\n"
            f"📅 {N('TODAY ALL')}: {N(str(today_all))}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━",
            reply_markup=back_menu(),
        )
        return

    if data == "menu_admin":
        context.user_data["awaiting_admin_text"] = True
        await _send_or_edit(
            update, context,
            f"✉️ {S('TEXT ADMIN')}\n\n"
            f"{N('SEND YOUR TEXT / PHOTO / VIDEO / FILE')}",
            reply_markup=back_menu(),
        )
        return

    if data == "menu_howto":
        await _send_or_edit(
            update, context,
            f"📖 {S('HOW TO USE')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔐 {S('ENCODE')}\n"
            f"{N('1. PRESS ENCODE')}\n"
            f"{N('2. SEND YOUR .PY FILE')}\n"
            f"{N('3. PICK A TOOL')}\n"
            f"{N('4. ENC 1 ASKS FOR PASSWORD')}\n"
            f"{N('5. RECEIVE ENCODED FILE')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🧰 {S('TOOLS')}\n"
            f"🔑 {N('ENC 1')} — {N('PASSWORD PROTECTED')}\n"
            f"🔀 {N('ENC 2')} — {N('SHUFFLE BASE64')}\n"
            f"🔢 {N('ENC 3')} — {N('DIGITS + SO FALLBACK')}\n"
            f"⚙️ {N('ENC 4')} — {N('OMEGA FINAL BASE64')}\n"
            f"😀 {N('EMOJI')} — {N('EMOJI ENCODED')}\n"
            f"🔢 {N('NUMBER')} — {N('DIGITS OMEGA')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"▶️ {N('RUN THE ENCODED FILE WITH PYTHON')}",
            reply_markup=back_menu(),
        )
        return

    if data.startswith("tool:"):
        tool = data.split(":", 1)[1]
        ctx = context.user_data
        if ctx.get("src_path") is None:
            await _send_or_edit(update, context, "⚠️ " + S("SEND A FILE FIRST"))
            return
        if tool == "ENC 1":
            ctx["awaiting_pw"] = True
            ctx["pending_tool"] = "ENC 1"
            await _send_or_edit(
                update, context,
                "🔑 " + S("SET PASSWORD"),
                reply_markup=back_menu(),
            )
            return
        await _do_encode(update, context, tool)


async def on_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.add_user(user.id, user.username, user.first_name)
    if db.is_banned(user.id):
        await update.message.reply_text("⛔ " + S("YOU ARE BANNED"))
        return
    if not context.user_data.get("awaiting_file"):
        await update.message.reply_text("⚠️ " + S("PRESS /START FIRST"))
        return
    doc = update.message.document
    if not doc or not doc.file_name.endswith(".py"):
        await update.message.reply_text("⚠️ " + S("ONLY .PY FILES SUPPORTED"))
        return
    f = await doc.get_file()
    data = bytes(await f.download_as_bytearray())
    if len(data) > 2 * 1024 * 1024:
        await update.message.reply_text("⚠️ " + S("FILE TOO LARGE (MAX 2MB)"))
        return
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".py")
    tmp.write(data)
    tmp.close()
    context.user_data["src_path"] = tmp.name
    context.user_data["src_name"] = doc.file_name
    context.user_data["awaiting_file"] = False

    kb = [[InlineKeyboardButton(S(t), callback_data=f"tool:{t}")] for t in TOOLS]
    kb.append([InlineKeyboardButton("🔙 " + S("BACK"), callback_data="back_home")])
    await update.message.reply_text(
        f"📁 {S('FILE RECEIVED')}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📄 {doc.file_name}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 {S('CHOOSE TOOL')}",
        reply_markup=InlineKeyboardMarkup(kb),
    )


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ctx = context.user_data
    user = update.effective_user
    if ctx.get("awaiting_admin_text"):
        await _forward_to_admin(update, context)
        return
    if ctx.get("awaiting_pw"):
        ctx["pw"] = update.message.text
        ctx["awaiting_pw"] = False
        ctx["awaiting_pw_confirm"] = True
        try:
            await update.message.delete()
        except Exception:
            pass
        await update.message.reply_text(
            "🔑 " + S("CONFIRM PASSWORD"),
            reply_markup=back_menu(),
        )
        return
    if ctx.get("awaiting_pw_confirm"):
        if update.message.text != ctx.get("pw"):
            ctx["awaiting_pw_confirm"] = False
            try:
                await update.message.delete()
            except Exception:
                pass
            await update.message.reply_text(
                f"❌ {S('PASSWORDS DO NOT MATCH')}\n\n{N('PRESS /START AND TRY AGAIN')}",
                reply_markup=back_menu(),
            )
            return
        ctx["awaiting_pw_confirm"] = False
        try:
            await update.message.delete()
        except Exception:
            pass
        await _do_encode(update, context, ctx.get("pending_tool", "ENC 1"))


async def _forward_to_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ctx = context.user_data
    ctx["awaiting_admin_text"] = False

    from telegram import Bot
    admin_bot = Bot(ADMIN_BOT_TOKEN)

    header = f"✉️ FROM {user_tag(user.id, user.username, user.first_name)}"
    msg = update.message
    try:
        if msg.text:
            await admin_bot.send_message(ADMIN_CHAT_ID, f"{header}\n\n{msg.text}")
        elif msg.photo:
            await admin_bot.send_message(ADMIN_CHAT_ID, header)
            await admin_bot.send_photo(
                ADMIN_CHAT_ID, msg.photo[-1].file_id, caption=msg.caption or ""
            )
        elif msg.video:
            await admin_bot.send_message(ADMIN_CHAT_ID, header)
            await admin_bot.send_video(
                ADMIN_CHAT_ID, msg.video.file_id, caption=msg.caption or ""
            )
        elif msg.document:
            await admin_bot.send_message(ADMIN_CHAT_ID, header)
            await admin_bot.send_document(
                ADMIN_CHAT_ID, msg.document.file_id, caption=msg.caption or ""
            )
        else:
            await admin_bot.send_message(ADMIN_CHAT_ID, header)
        await update.message.reply_text(
            "✅ " + S("SENT TO ADMIN"),
            reply_markup=back_menu(),
        )
    except Exception as e:
        await update.message.reply_text(f"❌ {S('FAILED')}: {e}")


async def _do_encode(update, context, tool):
    ctx = context.user_data
    src_path = ctx.get("src_path")
    src_name = ctx.get("src_name", "file.py")
    if not src_path or not os.path.isfile(src_path):
        await update.effective_message.reply_text("⚠️ " + S("FILE MISSING, SEND AGAIN"))
        return

    with open(src_path, "rb") as f:
        raw = f.read()
    try:
        source = raw.decode("utf-8")
    except UnicodeDecodeError:
        source = raw.decode("latin-1")

    name, mod = TOOLS[tool]
    pw = ctx.get("pw")
    try:
        wrapper = mod.encode(source, pw)
    except Exception as e:
        await update.effective_message.reply_text(f"❌ {S('ENCODE FAILED')}: {e}")
        return

    lines, bytes_ = count_lines_bytes(wrapper.encode("utf-8"))

    base = os.path.splitext(os.path.basename(src_name))[0]
    out_name = f"{base}(zyksu_enc).py"

    bio = io.BytesIO(wrapper.encode("utf-8"))
    bio.name = out_name
    user = update.effective_user

    await update.effective_message.reply_document(
        document=bio,
        filename=out_name,
        caption=(
            f"✅ {S('ENCODING COMPLETED')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🎯 {S('TOOL')}: {N(tool)}\n"
            f"📝 {S('NAME')}: {N(name)}\n"
            f"📄 {S('LINES')}: {N(str(lines))}\n"
            f"💾 {S('BYTES')}: {N(str(bytes_))}\n"
            f"📁 {S('FILE')}: {out_name}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━"
        ),
        reply_markup=back_menu(),
    )

    db.log_encode(user.id, tool, out_name, lines, bytes_)

    try:
        from telegram import Bot
        p = Bot(PERSONAL_BOT_TOKEN)
        bio2 = io.BytesIO(wrapper.encode("utf-8"))
        bio2.name = out_name
        await p.send_document(
            ADMIN_CHAT_ID,
            document=bio2,
            filename=out_name,
            caption=(
                f"FROM {user_tag(user.id, user.username, user.first_name)}\n"
                f"TOOL: {tool}\nFILE: {out_name}\n"
                f"LINES: {lines}\nBYTES: {bytes_}"
            ),
        )
    except Exception:
        pass

    try:
        os.remove(src_path)
    except Exception:
        pass
    for k in ("src_path", "src_name", "pw", "pending_tool"):
        ctx.pop(k, None)


def register(app: Application):
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.Document.ALL, on_file))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))