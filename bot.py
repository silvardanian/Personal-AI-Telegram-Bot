import os
import logging
import asyncio
from tools.pdf_builder import build_pdf
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)
from agents.orchestrator import run_pipeline
from tools.email_sender import send_email

load_dotenv()

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Conversation states
(WAITING_FILE, WAITING_DURATION, WAITING_AUDIENCE,
 WAITING_RECIPIENT_NAME, WAITING_SENDER_NAME, WAITING_EMAIL) = range(6)

# Per-user session storage
sessions = {}


def clean(text: str) -> str:
    return text.replace("**", "").replace("__", "").replace("*", "").strip()


# --- /start ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to the AI Teaching Assistant Bot!\n\n"
        "I can turn your lecture slides (PDF or PPTX) into a full teaching plan.\n\n"
        "Commands:\n"
        "/plan — Create a teaching plan from your slides\n"
        "/research — Get web resources for your topic\n"
        "/status — Check current session state\n"
        "/send — Email the latest approved plan\n"
        "/help — Show help\n\n"
        "Start with /plan and upload your slides!"
    )


# --- /help ---
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "How to use this bot:\n\n"
        "1. /plan — Upload slides, answer questions, get a full teaching plan\n"
        "2. /research — Get web resources related to your last plan\n"
        "3. /status — See uploaded files and current session state\n"
        "4. /send — Send the plan by email after reviewing it\n"
        "5. /help — Show this help message\n\n"
        "Limitations:\n"
        "- Only PDF and PPTX files are supported\n"
        "- Local LLM must be running\n"
        "- Email requires Gmail App Password in .env"
    )


# --- /plan conversation ---
async def plan_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    sessions[chat_id] = {}
    await update.message.reply_text("📎 Please upload your PDF or PPTX lecture file now.")
    return WAITING_FILE


async def receive_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    doc = update.message.document

    if doc is None:
        await update.message.reply_text("Please send a PDF or PPTX file.")
        return WAITING_FILE

    if not (doc.file_name.endswith(".pdf") or doc.file_name.endswith(".pptx")):
        await update.message.reply_text("❌ Only PDF and PPTX files are supported. Please try again.")
        return WAITING_FILE

    file = await doc.get_file()
    save_path = f"/tmp/{chat_id}_{doc.file_name}"
    await file.download_to_drive(save_path)

    sessions[chat_id]["file_path"] = save_path
    sessions[chat_id]["file_name"] = doc.file_name

    await update.message.reply_text(f"✅ Got {doc.file_name}!\n\nHow many minutes is the session? (e.g. 60)")
    return WAITING_DURATION


async def receive_duration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text("Please enter a number (e.g. 90).")
        return WAITING_DURATION

    sessions[chat_id]["duration"] = int(text)
    await update.message.reply_text("👥 Who is the audience? (e.g. undergraduate students, professionals)")
    return WAITING_AUDIENCE


async def receive_audience(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    sessions[chat_id]["audience"] = update.message.text.strip()
    await update.message.reply_text("👤 What is the recipient's name? (e.g. Dr. Smith)")
    return WAITING_RECIPIENT_NAME


async def receive_recipient_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    sessions[chat_id]["recipient_name"] = update.message.text.strip()
    await update.message.reply_text("✍️ What is your name? (to sign the email)")
    return WAITING_SENDER_NAME


async def receive_sender_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    sessions[chat_id]["sender_name"] = update.message.text.strip()
    await update.message.reply_text("📧 What email address should the plan be sent to?")
    return WAITING_EMAIL


async def receive_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    email = update.message.text.strip()
    sessions[chat_id]["recipient_email"] = email
    sessions[chat_id]["language"] = "English"

    await update.message.reply_text("⏳ Running the full pipeline... this may take a few minutes.")

    s = sessions[chat_id]
    try:
        result = run_pipeline(
            file_path=s["file_path"],
            duration=s["duration"],
            audience=s["audience"],
            language=s["language"],
            recipient_email=s["recipient_email"],
            recipient_name=s["recipient_name"],
            sender_name=s["sender_name"],
        )
        sessions[chat_id]["result"] = result

        # Message 1: Overview + short summary
        await update.message.reply_text(
            f"📚 Teaching Package Ready\n\n"
            f"🎯 Audience: {result['audience']}\n"
            f"⏱ Duration: {result['duration']} minutes\n\n"
            f"📋 Summary:\n{clean(result['short_summary'])}"
        )
        await asyncio.sleep(2)

        # Message 2: Brief mention only (full plan is in email attachment)
        await update.message.reply_text(
            "📅 The full teaching plan is being prepared and will be included in the email attachment."
        )
        await asyncio.sleep(2)

        # Message 3: Web Resources
        web_results = result.get("web_results", [])
        valid_links = [r for r in web_results if r.get("url")]
        if valid_links:
            lines = ["🔗 Useful Links:\n"]
            for r in valid_links:
                lines.append(f"• {r['title']}\n  {r['url']}\n  {r['summary'][:100]}\n")
            await update.message.reply_text("\n".join(lines))
        else:
            await update.message.reply_text("🔗 Useful Links: Not available")
        await asyncio.sleep(2)

        # Message 4: Done
        await update.message.reply_text(
            f"The full plan and summary will be included in the email.\n\n"
            f"Use /send to send it to {result['recipient_name']} ({email})."
        )

    except Exception as e:
        await update.message.reply_text(f"❌ Error during pipeline: {str(e)}")

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Cancelled.")
    return ConversationHandler.END


# --- /research ---
async def research(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    result = sessions.get(chat_id, {}).get("result")

    if not result:
        await update.message.reply_text("No plan found. Run /plan first.")
        return

    web_results = result.get("web_results", [])
    valid_links = [r for r in web_results if r.get("url")]
    if not valid_links:
        await update.message.reply_text("No web results found.")
        return

    lines = ["🔗 Web Resources:\n"]
    for r in valid_links:
        lines.append(f"• {r['title']}\n  {r['url']}\n  {r['summary'][:150]}\n")
    await update.message.reply_text("\n".join(lines))


# --- /status ---
async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    s = sessions.get(chat_id, {})

    if not s:
        await update.message.reply_text("No active session. Use /plan to start.")
        return

    msg = "📊 Session Status:\n"
    msg += f"• File: {s.get('file_name', 'None')}\n"
    msg += f"• Duration: {s.get('duration', 'Not set')} min\n"
    msg += f"• Audience: {s.get('audience', 'Not set')}\n"
    msg += f"• Recipient: {s.get('recipient_name', 'Not set')}\n"
    msg += f"• Sender: {s.get('sender_name', 'Not set')}\n"
    msg += f"• Email: {s.get('recipient_email', 'Not set')}\n"
    msg += f"• Plan ready: {'✅' if s.get('result') else '❌'}\n"

    await update.message.reply_text(msg)


# --- /send ---
async def send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    s = sessions.get(chat_id, {})
    result = s.get("result")

    if not result:
        await update.message.reply_text("No plan to send. Run /plan first.")
        return

    try:
        web_results = result.get("web_results", [])
        valid_links = [r for r in web_results if r.get("url")]

        pdf_bytes = build_pdf(
            title="Teaching Plan",
            audience=result["audience"],
            duration=result["duration"],
            summary=result["summary"],
            plan=result["revised_plan"],
            links=valid_links,
        )

        status_msg = send_email(
            to=result["recipient_email"],
            subject=f"Teaching Plan from {result['sender_name']}",
            body=result["email_body"],
            attachment_bytes=pdf_bytes,
            attachment_filename="teaching_plan.pdf",
            attachment_mime="application/pdf",
        )
        await update.message.reply_text(f"✅ {status_msg}")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to send email: {str(e)}")

# --- Main ---
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    plan_handler = ConversationHandler(
        entry_points=[CommandHandler("plan", plan_start)],
        states={
            WAITING_FILE: [
                MessageHandler(filters.Document.ALL, receive_file),
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_file),
            ],
            WAITING_DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_duration)],
            WAITING_AUDIENCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_audience)],
            WAITING_RECIPIENT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_recipient_name)],
            WAITING_SENDER_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_sender_name)],
            WAITING_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_email)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("help", help_command),
            CommandHandler("start", start),
            CommandHandler("status", status),
            CommandHandler("research", research),
            CommandHandler("send", send),
        ],
        allow_reentry=True,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("research", research))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("send", send))
    app.add_handler(plan_handler)

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()