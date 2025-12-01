import json
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

load_dotenv()
# === CONFIGURAZIONE ===
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
DATA_FILE = Path("impegni.json")


def load_impegni():
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_impegni(impegni):
    with DATA_FILE.open("w", encoding="utf-8") as f:
        json.dump(impegni, f, ensure_ascii=False, indent=2)


# === COMANDI BOT ===

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "Ciao! Sono il tuo bot-agenda 🗓️\n\n"
        "Comandi disponibili:\n"
        "/add AAAA-MM-GG HH:MM testo  - Aggiungi un impegno\n"
        "/list                        - Elenca i prossimi impegni\n"
        "/today                       - Impegni di oggi\n"
        "/help                        - Mostra questo messaggio"
    )
    await update.message.reply_text(msg)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Uso: /add 2025-12-03 14:30 Call con il dentista
    """
    if len(context.args) < 3:
        await update.message.reply_text(
            "Uso: /add AAAA-MM-GG HH:MM descrizione\n"
            "Esempio: /add 2025-12-03 14:30 Call con il dentista"
        )
        return

    date_str = context.args[0]
    time_str = context.args[1]
    testo = " ".join(context.args[2:])

    try:
        dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        await update.message.reply_text(
            "Formato data/ora non valido.\n"
            "Usa AAAA-MM-GG HH:MM (es. 2025-12-03 14:30)."
        )
        return

    impegni = load_impegni()
    impegno = {
        "datetime": dt.isoformat(),
        "testo": testo,
        "user_id": update.effective_user.id,
        "chat_id": update.effective_chat.id,
    }
    impegni.append(impegno)
    # Ordina per data
    impegni.sort(key=lambda x: x["datetime"])
    save_impegni(impegni)

    await update.message.reply_text(f"✔️ Aggiunto: {dt.strftime('%d/%m/%Y %H:%M')} – {testo}")


async def list_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    impegni = load_impegni()
    user_id = update.effective_user.id

    if user_id not in [41610951, 32288786]:
        await update.message.reply_text("Non ti conosco! Pussa via!")
        return 

    impegni_user = [i for i in impegni]

    if not impegni_user:
        await update.message.reply_text("Nessun impegno salvato 😇")
        return

    lines = ["📅 I tuoi prossimi impegni:"]
    for i in impegni_user[:20]:  # limitiamoci ai primi 20
        dt = datetime.fromisoformat(i["datetime"])
        lines.append(f"- {dt.strftime('%d/%m/%Y %H:%M')} – {i['testo']}")

    await update.message.reply_text("\n".join(lines))


async def today_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    impegni = load_impegni()
    user_id = update.effective_user.id

    if user_id not in [41610951, 32288786]:
        await update.message.reply_text("Non ti conosco! Pussa via!")
        return 

    today = datetime.now().date()
    today_impegni = []
    for i in impegni:
        if i["user_id"] != user_id:
            continue
        dt = datetime.fromisoformat(i["datetime"])
        if dt.date() == today:
            today_impegni.append((dt, i["testo"]))

    if not today_impegni:
        await update.message.reply_text("Oggi non hai impegni salvati 🎉")
        return

    lines = ["🗓️ Impegni di oggi:"]
    for dt, testo in sorted(today_impegni, key=lambda x: x[0]):
        lines.append(f"- {dt.strftime('%H:%M')} – {testo}")
    await update.message.reply_text("\n".join(lines))


# === MAIN ===

def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("list", list_cmd))
    app.add_handler(CommandHandler("today", today_cmd))

    app.run_polling()


if __name__ == "__main__":
    main()

