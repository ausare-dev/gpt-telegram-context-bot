import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Token
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')

# Groq API Key (бесплатный API для ChatGPT-подобных моделей)
# Получите бесплатный API ключ на https://console.groq.com/
# Groq предоставляет бесплатный доступ с щедрыми лимитами
GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')

# Модель для генерации (используем бесплатную модель от Groq)
# Актуальные модели: llama-3.1-8b-instant, gemma2-9b-it, llama-3.3-70b-versatile
GROQ_MODEL = 'llama-3.1-8b-instant'  # Быстрая и актуальная модель

