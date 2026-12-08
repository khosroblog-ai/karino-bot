
import os
import sqlite3
import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DB = "karino.db"

logging.basicConfig(level=logging.INFO)

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT,
                role TEXT
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT,
                description TEXT,
                budget TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)

def menu():
    return ReplyKeyboardMarkup([
        ["📝 ثبت پروژه", "🔍 مشاهده پروژه‌ها"],
        ["👤 حساب کاربری", "💼 ثبت‌نام فریلنسر"],
        ["📞 پشتیبانی"]
    ], resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام! به کارینو خوش آمدی 🚀\n"
        "بازار آنلاین پروژه و تخصص",
        reply_markup=menu()
    )

async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user = update.effective_user

    if text == "📝 ثبت پروژه":
        context.user_data["step"] = "title"
        await update.message.reply_text("عنوان پروژه را وارد کن:")

    elif text == "👤 حساب کاربری":
        await update.message.reply_text(
            f"شناسه شما: {user.id}\nنام: {user.full_name}"
        )

    elif text == "💼 ثبت‌نام فریلنسر":
        with sqlite3.connect(DB) as con:
            con.execute(
                "INSERT OR REPLACE INTO users VALUES (?, ?, ?)",
                (user.id, user.full_name, "freelancer")
            )
        await update.message.reply_text("ثبت‌نام فریلنسر با موفقیت انجام شد ✅")

    elif text == "🔍 مشاهده پروژه‌ها":
        with sqlite3.connect(DB) as con:
            projects = con.execute(
                "SELECT id, title, description, budget FROM projects "
                "WHERE status='approved' ORDER BY id DESC"
            ).fetchall()

        if not projects:
            await update.message.reply_text("هنوز پروژه‌ای منتشر نشده است.")
        else:
            for p in projects:
                await update.message.reply_text(
                    f"پروژه شماره {p[0]}\n"
                    f"عنوان: {p[1]}\n"
                    f"توضیحات: {p[2]}\n"
                    f"بودجه: {p[3]}"
                )

    elif text == "📞 پشتیبانی":
        await update.message.reply_text("برای پشتیبانی به مدیر ربات پیام بده.")

    elif context.user_data.get("step") == "title":
        context.user_data["title"] = text
        context.user_data["step"] = "description"
        await update.message.reply_text("توضیحات پروژه را وارد کن:")

    elif context.user_data.get("step") == "description":
        context.user_data["description"] = text
        context.user_data["step"] = "budget"
        await update.message.reply_text("بودجه پروژه را وارد کن:")

    elif context.user_data.get("step") == "budget":
        title = context.user_data["title"]
        description = context.user_data["description"]

        with sqlite3.connect(DB) as con:
            con.execute(
                "INSERT INTO projects (user_id, title, description, budget) "
                "VALUES (?, ?, ?, ?)",
                (user.id, title, description, text)
            )

        context.user_data.clear()
        await update.message.reply_text(
            "پروژه ثبت شد و پس از تأیید مدیر منتشر می‌شود. ✅",
            reply_markup=menu()
        )

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID or not ADMIN_ID:
        return

    with sqlite3.connect(DB) as con:
        projects = con.execute(
            "SELECT id, title FROM projects WHERE status='pending'"
        ).fetchall()

    if not projects:
        await update.message.reply_text("پروژه در انتظار تأیید وجود ندارد.")
        return

    for p in projects:
        await update.message.reply_text(
            f"#{p[0]} - {p[1]}\n"
            f"تأیید: /approve {p[0]}\n"
            f"رد: /reject {p[0]}"
        )

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID or not ADMIN_ID:
        return
    if not context.args:
        return
    with sqlite3.connect(DB) as con:
        con.execute(
            "UPDATE projects SET status='approved' WHERE id=?",
            (int(context.args[0]),)
        )
    await update.message.reply_text("پروژه تأیید شد ✅")

async def reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID or not ADMIN_ID:
        return
    if not context.args:
        return
    with sqlite3.connect(DB) as con:
        con.execute(
            "UPDATE projects SET status='rejected' WHERE id=?",
            (int(context.args[0]),)
        )
    await update.message.reply_text("پروژه رد شد.")

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN تنظیم نشده است.")

    init_db()
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("approve", approve))
    app.add_handler(CommandHandler("reject", reject))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))

    app.run_polling()

if __name__ == "__main__":
    main()
