import asyncio
import os
from telethon import TelegramClient, events, types
from telethon.tl.functions.channels import LeaveChannelRequest
from fpdf import FPDF
# =================================================================
# ⚙️ КОНФИГУРАЦИЯ (Получите ключи на https://my.telegram.org)
# =================================================================

# 2. Твои данные (проверь, чтобы всё было в кавычках, кроме ID)
API_ID = 12345678          # Замените на ваш API ID
API_HASH = 'ВАШ_ХЭШ'       # Замените на ваш API HASH
BOT_TOKEN ='ТОКЕН_БОТА'    # Замените на токен от @BotFather
ALLOWED_USERS = []         # Впишите ваш ID (например: [1234567, 8901234])

bot = TelegramClient('bot_session', API_ID, API_HASH)
user = TelegramClient('user_session', API_ID, API_HASH)
search_results = {}

def create_pdf(filename, data, category_name):
    pdf = FPDF()
    pdf.add_page()
    if os.path.exists("DejaVuSans.ttf"):
        pdf.add_font('DejaVu', '', 'DejaVuSans.ttf', uni=True)
        pdf.set_font('DejaVu', '', 12)
    else:
        pdf.set_font("Arial", size=12)
    
    pdf.cell(0, 10, text=f"Full Report: {category_name}", ln=True, align='C')
    pdf.ln(5)
    
    for i, d in enumerate(data, 1):
        name = d.name if d.name else "Noname"
        clean = "".join(c for c in name if c.isalnum() or c in " @#-_/().,")
        pdf.cell(0, 10, text=f"{i}. [ID: {d.id}] - {clean}", ln=True)
        if i % 25 == 0:
            pdf.add_page()
            
    pdf.ln(10)
    pdf.set_text_color(128, 128, 128)
    pdf.set_font('DejaVu', '', 8)
    msg = "Лицензия для TG CLEANER PRO. Автор: @OracleSpecter"
    pdf.cell(0, 10, text=msg, ln=True, align='C')
    pdf.output(filename)

async def connect_user():
    print("\n" + "="*45)
    print("      🧹 TG CLEANER PRO v1.0 🚀      ")
    print("="*45 + "\n")
    
    val = input("🔑 Введите ваш Telegram ID: ")
    if not val.isdigit() or int(val) not in ALLOWED_USERS:
        print("\n⛔️ ДОСТУП ЗАПРЕЩЕН. Писать: @OracleSpecter")
        return False

    await user.connect()
    if not await user.is_user_authorized():
        phone = input("\n📱 Номер телефона (+7...): ")
        try:
            print("⏳ Запрашиваю код...")
            await user.send_code_request(phone)
            print("✅ Запрос отправлен! Проверьте чат Telegram (не SMS).")
            code = input("📨 Код из Telegram: ")
            try:
                # Пытаемся зайти по коду
                await user.sign_in(phone, code)
            except Exception as e:
                # Если нужен пароль (2FA)
                if "password" in str(e).lower() or "protected" in str(e).lower():
                    pwd = input("🔐 Облачный пароль: ")
                    await user.sign_in(password=pwd)
                else:
                    raise e
        except Exception as e:
            print(f"❌ Ошибка при входе: {e}")
            return False
    
    print("\n✅ Успешный вход!")
    return True

@bot.on(events.NewMessage(pattern='/start'))
async def start(event):
    if event.sender_id not in ALLOWED_USERS:
        msg = f"⛔️ Доступ ограничен. ID: {event.sender_id}\nАдмин: @OracleSpecter"
        await event.respond(msg)
        return
        
    btns = [
        [types.KeyboardButtonCallback('📢 Каналы', b'get_channels')],
        [types.KeyboardButtonCallback('👥 Группы', b'get_groups')],
        [types.KeyboardButtonCallback('🤖 Боты', b'get_bots')]
    ]
    await event.respond("🧹 **Меню очистки**\nВыберите категорию:", buttons=btns)

@bot.on(events.CallbackQuery())
async def handler(event):
    if event.sender_id not in ALLOWED_USERS:
        return
        
    action = event.data.decode()
    await event.answer("⏳ Сканирую...", alert=False)
    dialogs = []
    cat = ""
    
    async for d in user.iter_dialogs():
        if action == 'get_channels' and d.is_channel:
            dialogs.append(d)
            cat = "Каналы"
        elif action == 'get_groups' and d.is_group:
            dialogs.append(d)
            cat = "Группы"
        elif action == 'get_bots' and (d.is_user and d.entity.bot):
            dialogs.append(d)
            cat = "Боты"
            
    if not dialogs:
        await event.respond("🔍 Ничего не найдено.")
        return
        
    search_results[event.sender_id] = dialogs
    header = f"📂 **Найдено ({cat}): {len(dialogs)}**\n\n"
    lines = [f"**{i}**. {d.name[:35]}" for i, d in enumerate(dialogs[:100], 1)]
    full_text = header + "\n".join(lines)
    
    if len(full_text) > 4000:
        full_text = full_text[:3950] + "\n..."
        
    await event.respond(full_text)
    
    pdf_file = f"Report_{event.sender_id}.pdf"
    try:
        create_pdf(pdf_file, dialogs, cat)
        await event.respond(f"📄 Полный список ({cat}) в PDF:", file=pdf_file)
        if os.path.exists(pdf_file):
            os.remove(pdf_file)
    except Exception as e:
        print(f"PDF Error: {e}")
        
    instr = "📝 **КАК ВЫБРАТЬ?**\n\n✅ Оставить: номера через пробел (1 5).\n🗑 Удалить всё: цифра 0."
    await event.respond(instr)

@bot.on(events.NewMessage())
async def message_handler(event):
    if event.sender_id not in ALLOWED_USERS:
        return
    if event.text.startswith('/'):
        return
    if event.sender_id not in search_results:
        return
    if event.text.strip().upper() == "ДА":
        return
        
    try:
        text = event.text.strip()
        all_d = search_results[event.sender_id]
        if text == "0":
            to_del = all_d
            kept = "НИЧЕГО (полная очистка)"
        else:
            idx = [int(x) for x in text.split()]
            to_del = [d for i, d in enumerate(all_d, 1) if i not in idx]
            names_list = [d.name for i, d in enumerate(all_d, 1) if i in idx]
            kept = ", ".join(names_list) if names_list else "Ничего"
            
        if not to_del:
            await event.respond("✅ Отмена. Всё сохранено.")
            return
            
        search_results[f"p_{event.sender_id}"] = to_del
        msg = f"🚀 **ПРОВЕРКА**\n\n✅ **ОСТАВЛЯЕМ:** {kept}\n🗑 **УДАЛЯЕМ:** {len(to_del)} шт.\n\nНапишите **ДА** для запуска."
        await event.respond(msg)
    except:
        await event.respond("❌ Введите номера или 0.")

@bot.on(events.NewMessage(pattern='(?i)^ДА$'))
async def confirm_handler(event):
    key = f"p_{event.sender_id}"
    if key not in search_results:
        return
        
    to_del = search_results[key]
    m = await event.respond(f"⚠️ Удаляю {len(to_del)} объектов...")
    count = 0
    
    for d in to_del:
        try:
            if d.is_channel or d.is_group:
                await user(LeaveChannelRequest(d.entity))
            else:
                await user.delete_dialog(d.entity)
            count += 1
            if count % 5 == 0:
                await m.edit(f"⏳ Удалено: {count}/{len(to_del)}...")
            await asyncio.sleep(0.6)
        except:
            continue
            
    await event.respond(f"✅ Готово! Удалено: {count}.")
    search_results.pop(key, None)
    search_results.pop(event.sender_id, None)

async def main():
    await bot.start(bot_token=BOT_TOKEN)
    if await connect_user():
        await asyncio.gather(bot.run_until_disconnected(), user.run_until_disconnected())

if __name__ == '__main__':
    asyncio.run(main())