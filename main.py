import os
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from app.handlers import start, send_quiz, get_file_id, button_click

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

if __name__ == '__main__':

    
    app = ApplicationBuilder().token(TOKEN).build()
    
    # Handlerlarni ro'yxatdan o'tkazish
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('quiz', send_quiz))
    app.add_handler(MessageHandler(filters.PHOTO, get_file_id))
    app.add_handler(CallbackQueryHandler(button_click))
    
    print("Bot muvaffaqiyatli ishga tushdi...")
    app.run_polling()