import os, asyncio
from dotenv import load_dotenv
from telegram import Update, WebAppInfo, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from .llm import parse_log
from .db import init_db, add_event

load_dotenv()
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url=os.getenv("WEBAPP_URL","")
    keyboard=[[InlineKeyboardButton("Открыть Ihor Boost",web_app=WebAppInfo(url=url))]] if url.startswith("https://") else []
    await update.message.reply_text("Ihor Boost готов. Отправь запись текстом или открой Mini App.",reply_markup=InlineKeyboardMarkup(keyboard) if keyboard else None)

async def log_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text=update.message.text
    day=update.message.date.date().isoformat()
    parsed=await parse_log(text,day)
    parsed["source"]="tg_text"
    add_event(day,"quick_log",parsed)
    if parsed.get("needs_manual_review"):
        await update.message.reply_text("Запись сохранена. Для точного разбора настрой LLM API или уточни запись в Mini App.")
    else:
        await update.message.reply_text("Запись сохранена и разобрана. Открой Mini App, чтобы увидеть обновлённую статистику.")

def main():
    token=os.getenv("BOT_TOKEN")
    if not token: raise RuntimeError("Заполни BOT_TOKEN в .env")
    init_db()
    app=Application.builder().token(token).build()
    app.add_handler(CommandHandler("start",start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,log_text))
    app.run_polling()
if __name__=="__main__": main()
