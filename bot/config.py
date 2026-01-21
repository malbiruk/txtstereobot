import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
CACHE_CHANNEL_ID = int(os.environ["CACHE_CHANNEL_ID"])
