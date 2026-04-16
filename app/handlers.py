import asyncio
import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from app.database import load_quiz

ADMIN_ID = 1402478160 

# Foydalanuvchilarning holatini saqlash uchun lug'at
user_sessions = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🇬🇧 Welcome to Vocabulary Bot!\n"
        "Quizni boshlash uchun /quiz buyrug'ini bosing."
    )

async def get_file_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    fid = update.message.photo[-1].file_id
    data = load_quiz()
    new_question = {
        "id": len(data) + 1,
        "question": "New Question?",
        "file_id": fid,
        "options": ["Option A", "Option B", "Option C"],
        "correct": "Option A"
    }
    data.append(new_question)
    with open('questions.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)
    await update.message.reply_text(f"✅ Saqlandi! File ID: `{fid}`")

# Savolni chiqarish funksiyasi
async def show_question(chat_id, user_id, q_index, context):
    data = load_quiz()
    
    if q_index >= len(data):
        await context.bot.send_message(chat_id, "🏁 Quiz finished! Great job!")
        if user_id in user_sessions:
            del user_sessions[user_id]
        return

    q = data[q_index]
    
    # 1. Avval savol matnini yuboramiz
    await context.bot.send_message(
        chat_id=chat_id,
        text=f"❓ *Question {q_index + 1}:* {q['question']}\n\nChoose the correct image below:",
        parse_mode='Markdown'
    )

    # 2. Variantlarni (har birini o'z rasmi bilan) yuboramiz
    msg_ids = []
    for opt in q['options']:
        # Har bir variant uchun alohida tugma
        keyboard = [[InlineKeyboardButton(f"Select Option {opt['text']}", callback_data=f"quiz:{q_index}:{opt['text']}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Har bir rasm va uning tagida tugma
        m = await context.bot.send_photo(
            chat_id=chat_id,
            photo=opt['file_id'], # Endi file_id option ichidan olinadi
            caption=f"Option {opt['text']}",
            reply_markup=reply_markup
        )
        msg_ids.append(m.message_id)

    # Taymerni ishga tushirish (Taymerga msg_ids ro'yxatini uzatamiz)
    timer_task = asyncio.create_task(start_timer(chat_id, user_id, msg_ids, q_index, context))
    user_sessions[user_id] = {
        "current_index": q_index, 
        "msg_ids": msg_ids, 
        "timer_task": timer_task
    }
# 30 soniyalik taymer funksiyasi
async def start_timer(chat_id, user_id, message_id, q_index, context):
    await asyncio.sleep(30)
    
    # Agar foydalanuvchi hali ham shu savolda bo'lsa va javob bermagan bo'lsa
    if user_id in user_sessions and user_sessions[user_id]["current_index"] == q_index:
        data = load_quiz()
        correct_ans = data[q_index]['correct']
        
        try:
            # Xabarni tahrirlab, to'g'ri javobni ko'rsatish
            await context.bot.edit_message_caption(
                chat_id=chat_id,
                message_id=message_id,
                caption=f"⏰ *Time is up!*\n❌ Correct answer was: *{correct_ans}*",
                reply_markup=None,
                parse_mode='Markdown'
            )
            # 2 soniya kutib keyingi savolga o'tamiz
            await asyncio.sleep(2)
            await show_question(chat_id, user_id, q_index + 1, context)
        except Exception as e:
            print(f"Timer error: {e}")

async def send_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    # Quizni 0-savoldan boshlaymiz
    await show_question(chat_id, user_id, 0, context)

async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query.data.startswith("quiz:"):
        return
    
    await query.answer()
    user_id = query.from_user.id
    chat_id = query.message.chat_id
    
    # Callback ma'lumotlarini ajratish
    _, q_index, user_answer = query.data.split(':')
    q_index = int(q_index)

    # Xavfsizlik tekshiruvi: foydalanuvchi joriy sessiyadami?
    if user_id not in user_sessions or user_sessions[user_id]["current_index"] != q_index:
        return

    # Taymerni to'xtatish (javob berildi)
    if user_sessions[user_id].get("timer_task"):
        user_sessions[user_id]["timer_task"].cancel()

    data = load_quiz()
    question = data[q_index]
    
    # Javobni tekshirish
    if user_answer == question['correct']:
        text = f"✅ *Correct! It's {user_answer}*"
    else:
        text = f"❌ *Wrong!*\nYour answer: {user_answer}\n✅ Correct: *{question['correct']}*"

    # Xabarni natija bilan yangilash
    await query.edit_message_caption(caption=text, reply_markup=None, parse_mode='Markdown')
    
    # 2 soniya kutib keyingi savolga o'tish
    await asyncio.sleep(2)
    await show_question(chat_id, user_id, q_index + 1, context)