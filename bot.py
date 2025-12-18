import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from groq import Groq
import config

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация Groq клиента (бесплатный API для ChatGPT-подобных моделей)
groq_client = Groq(api_key=config.GROQ_API_KEY)

# Хранилище контекста диалогов (в памяти)
# В продакшене лучше использовать базу данных
user_contexts = {}


def get_user_context(user_id: int) -> list:
    """Получить контекст диалога пользователя"""
    if user_id not in user_contexts:
        user_contexts[user_id] = []
    return user_contexts[user_id]


def reset_user_context(user_id: int):
    """Сбросить контекст диалога пользователя"""
    user_contexts[user_id] = []


def create_new_request_keyboard():
    """Создать клавиатуру с кнопкой 'Новый запрос'"""
    keyboard = [[InlineKeyboardButton("🔄 Новый запрос", callback_data='new_request')]]
    return InlineKeyboardMarkup(keyboard)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user_id = update.effective_user.id
    reset_user_context(user_id)
    
    welcome_message = (
        "👋 Привет! Я бот с интеграцией ChatGPT.\n\n"
        "Я могу помочь вам с различными вопросами и задачами. "
        "Просто отправьте мне текстовое сообщение, и я сгенерирую ответ на основе вашего запроса.\n\n"
        "Я помню контекст нашего разговора, чтобы давать более качественные ответы.\n\n"
        "Используйте /help для получения дополнительной информации."
    )
    
    await update.message.reply_text(
        welcome_message,
        reply_markup=create_new_request_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = (
        "📚 Справка по использованию бота:\n\n"
        "• /start - Начать новый диалог (сбросить контекст)\n"
        "• /help - Показать эту справку\n"
        "• Отправьте текстовое сообщение - получить ответ от ChatGPT\n\n"
        "💡 Совет: Бот сохраняет историю диалога для более качественных ответов. "
        "Используйте кнопку 'Новый запрос' или команду /start для сброса контекста."
    )
    
    await update.message.reply_text(
        help_text,
        reply_markup=create_new_request_keyboard()
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    user_id = update.effective_user.id
    user_message = update.message.text
    
    # Показываем индикатор печати
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    
    try:
        # Получаем контекст пользователя
        context_messages = get_user_context(user_id)
        
        # Добавляем сообщение пользователя в контекст
        context_messages.append({
            "role": "user",
            "content": user_message
        })
        
        # Генерируем ответ через Groq API (бесплатный ChatGPT-подобный API)
        chat_completion = groq_client.chat.completions.create(
            messages=context_messages,
            model=config.GROQ_MODEL,
            temperature=0.7,
            max_tokens=1024,
        )
        
        bot_response = chat_completion.choices[0].message.content
        
        # Добавляем ответ бота в контекст
        context_messages.append({
            "role": "assistant",
            "content": bot_response
        })
        
        # Отправляем ответ пользователю
        await update.message.reply_text(
            bot_response,
            reply_markup=create_new_request_keyboard()
        )
        
    except Exception as e:
        logger.error(f"Ошибка при обработке сообщения: {e}")
        error_message = (
            "❌ Произошла ошибка при генерации ответа. "
            "Пожалуйста, попробуйте еще раз или используйте /start для начала нового диалога."
        )
        await update.message.reply_text(
            error_message,
            reply_markup=create_new_request_keyboard()
        )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий на кнопки"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    if query.data == 'new_request':
        reset_user_context(user_id)
        message = (
            "🔄 Контекст диалога сброшен!\n\n"
            "Теперь вы можете начать новый диалог. "
            "Отправьте мне любое сообщение, и я отвечу на него."
        )
        await query.edit_message_text(
            message,
            reply_markup=create_new_request_keyboard()
        )


def main():
    """Основная функция запуска бота"""
    if not config.TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN не установлен! Установите его в файле .env")
        return
    
    if not config.GROQ_API_KEY:
        logger.error("GROQ_API_KEY не установлен! Установите его в файле .env")
        return
    
    # Создаем приложение
    application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()
    
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Удаляем webhook перед запуском polling
    try:
        import asyncio
        loop = asyncio.get_event_loop()
        loop.run_until_complete(application.bot.delete_webhook(drop_pending_updates=True))
        logger.info("Webhook удален, pending updates очищены")
    except Exception as e:
        logger.warning(f"Ошибка при удалении webhook: {e}")
    
    # Запускаем бота
    logger.info("Бот запущен...")
    try:
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True,
            close_loop=False
        )
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")


if __name__ == '__main__':
    main()

