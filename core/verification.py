from telegram import Bot
from config import CHANNELS


async def check_joined(bot: Bot, user_id: int):
    missing = []
    for ch in CHANNELS:
        try:
            member = await bot.get_chat_member(ch, user_id)
            if member.status in ("left", "kicked"):
                missing.append(ch)
        except Exception:
            missing.append(ch)
    return missing