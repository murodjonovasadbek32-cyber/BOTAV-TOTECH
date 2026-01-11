import logging
import html
import asyncio
import re
import time
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from db import init_db, add_user, get_user, update_user_status, get_all_users, get_user_count, archive_user, clear_all_data, set_user_language

# --- CONFIGURATION ---
TOKEN = "8459845580:AAH4uayA5i1-FXjhTi-yD6XC1DWL8qnCXmA"
ADMIN_ID = 6946915342

# --- LOGGING ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# --- GLOBAL VARIABLES ---
last_message_time = {} # Anti-Spam

# --- TEXTS DICTIONARY ---
TEXTS = {
    'uz': {
        'menu_photo': "📦 Uzum Marketda tovarim keldi",
        'menu_rating': "⭐ Uzum Marketda baholadim",
        'menu_gift': "🎁 Sovg'a olish",
        'menu_contact': "📞 Avto tech bilan bog'lanish",
        'menu_shop': "🏪 Uzum Marketdagi do'konimiz",
        'menu_lang': "⚙️ Tilni o'zgartirish",
        'choose_lang': "Assalomu alaykum! Iltimos, tilni tanlang:\n\nЗдравствуйте! Пожалуйста, выберите язык:",
        'main_menu': "Quyidagi bo'limlardan birini tanlang:",
        'ask_phone': "Botdan foydalanish uchun iltimos, telefon raqamingizni yuboring:",
        'share_phone': "📱 Telefon raqamni yuborish",
        'reg_success': "✅ Rahmat! Siz muvaffaqiyatli ro'yxatdan o'tdingiz.",
        'ask_order_id': "📦 Iltimos, Uzum Market buyurtma raqamingizni (ID) yozib yuboring.\nMasalan: 123456",
        'invalid_id': "❌ Noto'g'ri ID. Iltimos, faqat raqamlardan iborat buyurtma ID sini yuboring (Masalan: 759403).",
        'id_accepted': "✅ Buyurtma ID qabul qilindi!\n\nEndi iltimos, tovaringiz rasmini yuboring.\n📸 Rasmga olishingiz yoki 🖼 Galereyadan yuklashingiz mumkin.",
        'ask_rating_photo': "Iltimos, baholash skrinshotini yuboring.\n🖼 Galereyadan skrinshotni yuklang.",
        'wait_photo': "⏳ Sizning rasmingiz admin tekshiruvida. Javobni kuting.",
        'wait_rating': "⏳ Sizning skrinshotingiz admin tekshiruvida. Javobni kuting.",
        'completed': "✅ Bu bo'lim allaqachon bajarilgan va tasdiqlangan.",
        'new_cycle': "🔄 Yangi buyurtma boshlandi! Eski ma'lumotlar arxivlandi.",
        'promo_code': "🎉 Sizning promokodingiz: 8909. 5 000 so'm chegirma taqdim etildi!",
        'not_ready': "Siz hali barcha shartlarni bajarmadingiz. Iltimos, avval rasm va baholashni yakunlang.",
        'contact_info': "Bog'lanish uchun raqam: +998700598819\n(Bu raqam har doim ochiq)",
        'shop_link_msg': "Marhamat, Uzum Marketdagi do'konimizga o'ting:",
        'shop_button': "🛍 Do'konga o'tish",
        'photo_accepted_wait': "⏳ Rasm adminga yuborildi. Iltimos, javobni kuting...",
        'action_rejected': "❌ Rasmingiz/Skrinshotingiz rad etildi. Iltimos, qaytadan urinib sifatliroq rasm yuboring.",
        'action_confirmed_photo': "✅ Rasmingiz tasdiqlandi! Endi 'Baholash' qismini bajaring.",
        'action_confirmed_rating': "✅ Skrinshot tasdiqlandi! Endi sovg'a olishingiz mumkin.",
        'all_done': "🎉 Tabriklaymiz! Barcha shartlar bajarildi. Endi '🎁 Sovg'a olish' tugmasini bosing."
    },
    'ru': {
        'menu_photo': "📦 Мой товар прибыл (Uzum Market)",
        'menu_rating': "⭐ Я оценил (Uzum Market)",
        'menu_gift': "🎁 Получить подарок",
        'menu_contact': "📞 Связаться с Avto tech",
        'menu_shop': "🏪 Наш магазин в Uzum Market",
        'menu_lang': "⚙️ Изменить язык",
        'choose_lang': "Пожалуйста, выберите язык:",
        'main_menu': "Выберите один из разделов ниже:",
        'ask_phone': "Для использования бота, пожалуйста, отправьте свой номер телефона:",
        'share_phone': "📱 Отправить номер телефона",
        'reg_success': "✅ Спасибо! Вы успешно зарегистрировались.",
        'ask_order_id': "📦 Пожалуйста, отправьте номер заказа Uzum Market (ID).\nНапример: 123456",
        'invalid_id': "❌ Неверный ID. Пожалуйста, отправьте только цифры (Например: 759403).",
        'id_accepted': "✅ ID заказа принят!\n\nТеперь, пожалуйста, отправьте фото товара.\n📸 Сделайте фото или загрузите из 🖼 Галереи.",
        'ask_rating_photo': "Пожалуйста, отправьте скриншот оценки.\n🖼 Загрузите скриншот из галереи.",
        'wait_photo': "⏳ Ваше фото на проверке у админа. Ожидайте ответа.",
        'wait_rating': "⏳ Ваш скриншот на проверке у админа. Ожидайте ответа.",
        'completed': "✅ Этот раздел уже выполнен и подтвержден.",
        'new_cycle': "🔄 Начат новый заказ! Старые данные архивированы.",
        'promo_code': "🎉 Ваш промокод: 8909. Предоставлена скидка 5 000 сум!",
        'not_ready': "Вы еще не выполнили все условия. Пожалуйста, сначала завершите отправку фото и оценки.",
        'contact_info': "Номер для связи: +998700598819\n(Этот номер всегда доступен)",
        'shop_link_msg': "Добро пожаловать в наш магазин на Uzum Market:",
        'shop_button': "🛍 Перейти в магазин",
        'photo_accepted_wait': "⏳ Фото отправлено админу. Пожалуйста, ожидайте...",
        'action_rejected': "❌ Ваше фото/скриншот отклонено. Пожалуйста, отправьте более качественное изображение.",
        'action_confirmed_photo': "✅ Фото подтверждено! Теперь выполните раздел 'Оценка'.",
        'action_confirmed_rating': "✅ Скриншот подтвержден! Теперь вы можете получить подарок.",
        'all_done': "🎉 Поздравляем! Все условия выполнены. Нажмите '🎁 Получить подарок'."
    },
    'cyrl': {
        'menu_photo': "📦 Узум Маркетда товарим келди",
        'menu_rating': "⭐ Узум Маркетда баҳоладим",
        'menu_gift': "🎁 Совға олиш",
        'menu_contact': "📞 Avto tech билан боғланиш",
        'menu_shop': "🏪 Узум Маркетдаги дўконимиз",
        'menu_lang': "⚙️ Тилни ўзгартириш",
        'choose_lang': "Ассалому алайкум! Илтимос, тилни танланг:",
        'main_menu': "Қуйидаги бўлимлардан бирини танланг:",
        'ask_phone': "Ботдан фойдаланиш учун илтимос, телефон рақамингизни юборинг:",
        'share_phone': "📱 Телефон рақамни юбориш",
        'reg_success': "✅ Раҳмат! Сиз муваффақиятли рўйхатдан ўтдингиз.",
        'ask_order_id': "📦 Илтимос, Узум Маркет буюртма рақамингизни (ID) ёзиб юборинг.\nМасалан: 123456",
        'invalid_id': "❌ Нотўғри ID. Илтимос, фақат рақамлардан иборат буюртма ID сини юборинг (Масалан: 759403).",
        'id_accepted': "✅ Буюртма ID қабул қилинди!\n\nЭнди илтимос, товарингиз расмини юборинг.\n📸 Расмга олишингиз ёки 🖼 Галереядан юклашингиз мумкин.",
        'ask_rating_photo': "Илтимос, баҳолаш скриншотини юборинг.\n🖼 Галереядан скриншотни юкланг.",
        'wait_photo': "⏳ Сизнинг расмингиз админ текширувида. Жавобни кутинг.",
        'wait_rating': "⏳ Сизнинг скриншотингиз админ текширувида. Жавобни кутинг.",
        'completed': "✅ Бу бўлим аллақачон бажарилган ва тасдиқланган.",
        'new_cycle': "🔄 Янги буюртма бошланди! Эски маълумотлар архивланди.",
        'promo_code': "🎉 Сизнинг промокодингиз: 8909. 5 000 сўм чегирма тақдим этилди!",
        'not_ready': "Сиз ҳали барча шартларни бажармадингиз. Илтимос, аввал расм ва баҳолашни якунланг.",
        'contact_info': "Боғланиш учун рақам: +998700598819\n(Бу рақам ҳар доим очиқ)",
        'shop_link_msg': "Марҳамат, Узум Маркетдаги дўконимизга ўтинг:",
        'shop_button': "🛍 Дўконга ўтиш",
        'photo_accepted_wait': "⏳ Расм админга юборилди. Илтимос, жавобни кутинг...",
        'action_rejected': "❌ Расмингиз/Скриншотингиз рад этилди. Илтимос, қайтадан уриниб сифатлироқ расм юборинг.",
        'action_confirmed_photo': "✅ Расмингиз тасдиқланди! Энди 'Баҳолаш' қисмини бажаринг.",
        'action_confirmed_rating': "✅ Скриншот тасдиқланди! Энди совға олишингиз мумкин.",
        'all_done': "🎉 Табриклаймиз! Барча шартлар бажарилди. Энди '🎁 Совға олиш' тугмасини босинг."
    }
}

# Initialize DB
init_db()

# --- HELPER FUNCTIONS ---
def get_text(user_id, key):
    user = get_user(user_id)
    lang = user['language'] if user and 'language' in user else 'uz'
    return TEXTS.get(lang, TEXTS['uz']).get(key, "TEXT NOT FOUND")

async def show_lang_menu(update: Update):
    keyboard = [
        [KeyboardButton("🇺🇿 O'zbekcha"), KeyboardButton("🇷🇺 Русский")],
        [KeyboardButton("🇺🇿 Ўзбекча")]
    ]
    markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
    msg = TEXTS['uz']['choose_lang']
    await update.message.reply_text(msg, reply_markup=markup)

async def show_main_menu(update: Update, user_id):
    lang = get_user(user_id)['language']
    t = TEXTS[lang]
    
    keyboard = [
        [KeyboardButton(t['menu_photo'])],
        [KeyboardButton(t['menu_rating'])],
        [KeyboardButton(t['menu_gift']), KeyboardButton(t['menu_shop'])],
        [KeyboardButton(t['menu_contact']), KeyboardButton(t['menu_lang'])]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(t['main_menu'], reply_markup=reply_markup)

async def check_timeout(context: ContextTypes.DEFAULT_TYPE):
    job_data = context.job.data
    user_id = job_data['user_id']
    photo_type = job_data['photo_type']
    
    state = get_user(user_id)
    key = "photo_status" if photo_type == "photo" else "rating_status"
    
    if state and state.get(key) == "pending":
        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=f"⚠️ <b>DIQQAT!</b>\nAdmin, 10 daqiqa o'tdi, lekin foydalanuvchi ({user_id}) so'rovi haligacha javobsiz qoldi!",
                parse_mode="HTML"
            )
        except: pass

# --- HANDLERS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = get_user(user_id)
    
    if not user:
        # First time, ask language
        add_user(user_id, "", "", "", "") # Temp user
        await show_lang_menu(update)
    elif not user.get('phone'):
        # Just ask phone, assume default lang if not set or reused
        lang = user.get('language', 'uz')
        t = TEXTS[lang]
        keyboard = [[KeyboardButton(t['share_phone'], request_contact=True)]]
        markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
        await update.message.reply_text(t['ask_phone'], reply_markup=markup)
    else:
        await show_main_menu(update, user_id)

async def tozalash_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID: return
    
    clear_all_data()
    await update.message.reply_text("🗑 Barcha ma'lumotlar tozalandi! Bot yangi holatga keldi.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    
    # Pre-check for Language Selection
    if text == "🇺🇿 O'zbekcha":
        set_user_language(user_id, 'uz')
        await start(update, context) # Re-trigger start to checking phone
        return
    elif text == "🇷🇺 Русский":
        set_user_language(user_id, 'ru')
        await start(update, context)
        return
    elif text == "🇺🇿 Ўзбекча":
        set_user_language(user_id, 'cyrl')
        await start(update, context)
        return

    user = get_user(user_id)
    if not user:
        await start(update, context)
        return

    lang = user.get('language', 'uz')
    t = TEXTS[lang]

    # Anti-Spam
    now = time.time()
    if user_id in last_message_time:
        if now - last_message_time[user_id] < 1.0: return
    last_message_time[user_id] = now

    # Registration Check
    if not user.get('phone'):
        await start(update, context)
        return

    # Waiting for Order ID?
    if user.get("waiting_for") == "order_id":
        if re.match(r"^\d{5,}$", text):
            update_user_status(user_id, "waiting_for", "photo")
            await update.message.reply_text(t['id_accepted'])
        else:
            await update.message.reply_text(t['invalid_id'])
        return

    # --- MENU HANDLERS ---
    
    # 1. Photo Section
    if text == t['menu_photo']:
        status = user.get("photo_status")
        if status == "confirmed":
             archive_user(user_id)
             await update.message.reply_text(t['new_cycle'])
             update_user_status(user_id, "waiting_for", "order_id")
             await update.message.reply_text(t['ask_order_id'])
        elif status == "pending":
             await update.message.reply_text(t['wait_photo'])
        else:
            update_user_status(user_id, "waiting_for", "order_id")
            await update.message.reply_text(t['ask_order_id'])

    # 2. Rating Section
    elif text == t['menu_rating']:
        status = user.get("rating_status")
        if status == "confirmed":
             await update.message.reply_text(t['completed'])
        elif status == "pending":
             await update.message.reply_text(t['wait_rating'])
        else:
            update_user_status(user_id, "waiting_for", "rating")
            await update.message.reply_text(t['ask_rating_photo'])

    # 3. Gift Section
    elif text == t['menu_gift']:
        p = user.get("photo_status")
        r = user.get("rating_status")
        if p == "confirmed" and r == "confirmed":
            await update.message.reply_text(t['promo_code'])
        else:
            await update.message.reply_text(t['not_ready'])

    # 4. Contact
    elif text == t['menu_contact']:
        await update.message.reply_text(t['contact_info'])

    # 5. SHOP LINK (New!)
    elif text == t['menu_shop']:
        keyboard = [[InlineKeyboardButton(t['shop_button'], url="https://uzum.uz/uz/shop/avtotech1")]]
        markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(t['shop_link_msg'], reply_markup=markup)

    # 6. Change Language
    elif text == t['menu_lang']:
        await show_lang_menu(update)
    
    else:
        await update.message.reply_text(t['main_menu'])

async def handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    contact = update.message.contact
    
    if contact and contact.user_id == user_id:
        # Save info
        user = get_user(user_id)
        if not user:
            add_user(user_id, contact.phone_number, contact.first_name, "", "")
        else:
            add_user(user_id, contact.phone_number, contact.first_name, "", "") # Update
            
        lang = user.get('language', 'uz') if user else 'uz'
        t = TEXTS[lang]

        # Admin Notify
        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID, 
                text=f"🆕 New User: {contact.first_name} ({contact.phone_number})",
                parse_mode="HTML"
            )
        except: pass

        await update.message.reply_text(t['reg_success'], reply_markup=ReplyKeyboardRemove())
        await show_main_menu(update, user_id)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = get_user(user_id)
    if not user or not user.get('phone'):
        await start(update, context)
        return

    waiting_for = user.get("waiting_for")
    t = TEXTS[user.get('language', 'uz')]

    if waiting_for in ["photo", "rating"]:
        key = "photo_status" if waiting_for == "photo" else "rating_status"
        update_user_status(user_id, key, "pending")
        update_user_status(user_id, "waiting_for", None)

        # Admin Msg
        caption = f"New Photo from {user_id} ({waiting_for})"
        keyboard = [
            [
                InlineKeyboardButton("✅", callback_data=f"confirm_{waiting_for}_{user_id}"),
                InlineKeyboardButton("❌", callback_data=f"reject_{waiting_for}_{user_id}")
            ]
        ]
        await context.bot.send_photo(
            chat_id=ADMIN_ID,
            photo=update.message.photo[-1].file_id,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        await update.message.reply_text(t['photo_accepted_wait'])
    else:
        await update.message.reply_text(t['main_menu'])

async def handle_verification_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data.split('_')
    action = data[0]
    waiting = data[1]
    user_id = int(data[2])
    
    user = get_user(user_id)
    t = TEXTS[user.get('language', 'uz')] if user else TEXTS['uz']

    await query.answer()

    if action == "confirm":
        key = "photo_status" if waiting == "photo" else "rating_status"
        update_user_status(user_id, key, "confirmed")
        await query.edit_message_caption("Confirmed ✅")
        
        msg = t['action_confirmed_photo'] if waiting == "photo" else t['action_confirmed_rating']
        await context.bot.send_message(user_id, msg)
        
        # Check completion
        u2 = get_user(user_id)
        if u2['photo_status'] == 'confirmed' and u2['rating_status'] == 'confirmed':
            await context.bot.send_message(user_id, t['all_done'])

    elif action == "reject":
        key = "photo_status" if waiting == "photo" else "rating_status"
        update_user_status(user_id, key, "rejected")
        await query.edit_message_caption("Rejected ❌")
        await context.bot.send_message(user_id, t['action_rejected'])

# ADMIN COMMANDS
async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    count = get_user_count()
    await update.message.reply_text(f"Users: {count}")

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    msg = " ".join(context.args)
    users = get_all_users()
    for uid in users:
        try: await context.bot.send_message(uid, msg)
        except: pass
    await update.message.reply_text("Sent!")

if __name__ == '__main__':
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('tozalash', tozalash_command))
    app.add_handler(CommandHandler('stat', stats_command))
    app.add_handler(CommandHandler('xabar', broadcast_command))
    app.add_handler(MessageHandler(filters.CONTACT, handle_contact))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(handle_verification_callback))
    
    app.run_polling()
