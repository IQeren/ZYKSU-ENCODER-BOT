import os

ENCODE_BOT_TOKEN = os.environ["ENCODE_BOT_TOKEN"]
ADMIN_BOT_TOKEN = os.environ["ADMIN_BOT_TOKEN"]
VERIFY_BOT_TOKEN = os.environ["VERIFY_BOT_TOKEN"]
PERSONAL_BOT_TOKEN = os.environ["PERSONAL_BOT_TOKEN"]

ADMIN_CHAT_ID = int(os.environ["ADMIN_CHAT_ID"])

CHANNEL_1 = os.getenv("CHANNEL_1", "@zyksufirst")
CHANNEL_2 = os.getenv("CHANNEL_2", "@zyksuchat")

CHANNELS = [CHANNEL_1, CHANNEL_2]

DB_PATH = os.getenv("DB_PATH", "zyksu.db")

DEV_HANDLE = "@zyksu"
CHANNEL_HANDLE = "@zyksufirst"
GC_HANDLE = "@zyksuchat"