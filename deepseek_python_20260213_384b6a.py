import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, ConversationHandler, MessageHandler, filters

# Состояния для разговора
LENGTH, WIDTH, MATERIAL, TEXTURE, CORNERS, LAMPS, PIPES = range(7)

# Словарь для хранения данных пользователей
user_data = {}

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# ---------- КОМАНДА СТАРТ ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data[user_id] = {}
    
    await update.message.reply_text(
        "🧮 <b>Калькулятор натяжных потолков</b>\n\n"
        "Я помогу рассчитать примерную стоимость вашего потолка.\n"
        "Это займёт всего 30 секунд!\n\n"
        "👇 <b>Введите длину комнаты в метрах</b>\n"
        "(например: 4.5)",
        parse_mode='HTML'
    )
    return LENGTH

# ---------- ДЛИНА ----------
async def get_length(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    try:
        user_data[user_id]['length'] = float(update.message.text.replace(',', '.'))
        await update.message.reply_text(
            "✅ Принято!\n\n"
            "📐 <b>Введите ширину комнаты в метрах</b>\n"
            "(например: 3.2)",
            parse_mode='HTML'
        )
        return WIDTH
    except ValueError:
        await update.message.reply_text(
            "❌ Пожалуйста, введите число!\n"
            "Например: 4.5 или 3,2",
            parse_mode='HTML'
        )
        return LENGTH

# ---------- ШИРИНА ----------
async def get_width(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    try:
        user_data[user_id]['width'] = float(update.message.text.replace(',', '.'))
        
        keyboard = [
            [
                InlineKeyboardButton("🟦 ПВХ", callback_data='pvc'),
                InlineKeyboardButton("🧵 Тканевый", callback_data='fabric')
            ]
        ]
        await update.message.reply_text(
            "🎨 <b>Выберите материал потолка:</b>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )
        return MATERIAL
    except ValueError:
        await update.message.reply_text(
            "❌ Пожалуйста, введите число!",
            parse_mode='HTML'
        )
        return WIDTH

# ---------- МАТЕРИАЛ ----------
async def get_material(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user_data[user_id]['material'] = query.data
    
    keyboard = [
        [
            InlineKeyboardButton("✨ Глянцевый", callback_data='glossy'),
            InlineKeyboardButton("🎭 Матовый", callback_data='matte'),
            InlineKeyboardButton("💎 Сатиновый", callback_data='satin')
        ]
    ]
    await query.edit_message_text(
        "🎭 <b>Выберите фактуру:</b>",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='HTML'
    )
    return TEXTURE

# ---------- ФАКТУРА ----------
async def get_texture(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user_data[user_id]['texture'] = query.data
    
    await query.edit_message_text(
        "🔺 <b>Сколько углов в комнате?</b>\n"
        "Обычно 4, но бывает больше (эркеры, ниши)\n\n"
        "👉 <b>Введите количество углов:</b>",
        parse_mode='HTML'
    )
    return CORNERS

# ---------- УГЛЫ ----------
async def get_corners(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    try:
        user_data[user_id]['corners'] = int(update.message.text)
        await update.message.reply_text(
            "💡 <b>Сколько точечных светильников планируете?</b>\n"
            "(если не знаете — введите 0 или 4)",
            parse_mode='HTML'
        )
        return LAMPS
    except ValueError:
        await update.message.reply_text(
            "❌ Введите целое число!",
            parse_mode='HTML'
        )
        return CORNERS

# ---------- ЛАМПЫ ----------
async def get_lamps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    try:
        user_data[user_id]['lamps'] = int(update.message.text)
        await update.message.reply_text(
            "🔄 <b>Сколько обводов труб?</b>\n"
            "(если нет труб — введите 0)",
            parse_mode='HTML'
        )
        return PIPES
    except ValueError:
        await update.message.reply_text(
            "❌ Введите целое число!",
            parse_mode='HTML'
        )
        return LAMPS

# ---------- РАСЧЁТ ----------
async def get_pipes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    try:
        user_data[user_id]['pipes'] = int(update.message.text)
        
        # --- ЛОГИКА РАСЧЁТА ---
        d = user_data[user_id]
        area = d['length'] * d['width']
        
        # Базовая цена за м2
        if d['material'] == 'pvc':
            price_m = 400
        else:
            price_m = 900
            
        # Наценка за фактуру
        if d['texture'] == 'glossy':
            price_m += 50
        elif d['texture'] == 'satin':
            price_m += 30
            
        total = area * price_m
        total += (d['corners'] - 4) * 150
        total += d['lamps'] * 350
        total += d['pipes'] * 400
        
        if total < 3000:
            total = 3000
            
        # Форматируем цену с пробелами
        total_formatted = f"{int(total):,}".replace(",", " ")
        
        # --- РЕЗУЛЬТАТ И КНОПКИ ---
        keyboard = [
            [InlineKeyboardButton("📞 ЗАПИСАТЬСЯ НА БЕСПЛАТНЫЙ ЗАМЕР", callback_data='order')],
            [InlineKeyboardButton("🔄 РАССЧИТАТЬ ЗАНОВО", callback_data='restart')],
            [InlineKeyboardButton("📤 ОТПРАВИТЬ ДРУГУ", callback_data='share')]
        ]
        
        await update.message.reply_text(
            f"✅ <b>ГОТОВО! ПРИМЕРНАЯ СТОИМОСТЬ:</b>\n\n"
            f"💰 <b>{total_formatted} ₽</b>\n\n"
            f"━━━━━━━━━━━━━━━\n"
            f"📐 Площадь: {area:.1f} м²\n"
            f"🎨 Материал: {'ПВХ' if d['material']=='pvc' else 'Тканевый'}\n"
            f"✨ Фактура: {d['texture']}\n"
            f"🔺 Углы: {d['corners']}\n"
            f"💡 Светильники: {d['lamps']}\n"
            f"🔄 Обвод труб: {d['pipes']}\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"<i>⚠️ Точная цена после бесплатного замера</i>\n\n"
            f"👇 <b>Нажмите кнопку для записи:</b>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )
        
        return ConversationHandler.END
        
    except ValueError:
        await update.message.reply_text(
            "❌ Введите целое число!",
            parse_mode='HTML'
        )
        return PIPES

# ---------- ОБРАБОТКА КНОПОК ----------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == 'order':
        keyboard = [
            [InlineKeyboardButton("📞 Позвонить нам", callback_data='call', url='tel:+375XXXXXXXXX')],
            [InlineKeyboardButton("📱 Написать в WhatsApp", url='https://wa.me/375XXXXXXXXX')],
            [InlineKeyboardButton("◀️ В главное меню", callback_data='restart')]
        ]
        
        await query.edit_message_text(
            "✅ <b>ЗАЯВКА ПРИНЯТА!</b>\n\n"
            "Наш менеджер свяжется с вами в течение 15 минут.\n\n"
            "🔹 Бесплатный замер\n"
            "🔹 Выезд за 1 час\n"
            "🔹 Подарок при заказе\n\n"
            "<i>Или позвоните нам прямо сейчас:</i>",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='HTML'
        )
        
    elif query.data == 'restart':
        user_id = query.from_user.id
        user_data[user_id] = {}
        await query.edit_message_text(
            "🔄 <b>Новый расчёт</b>\n\n"
            "👇 Введите длину комнаты в метрах:",
            parse_mode='HTML'
        )
        return LENGTH
        
    elif query.data == 'share':
        await query.edit_message_text(
            "🔗 <b>Ссылка на бота:</b>\n"
            "https://t.me/ваш_бот_юзернейм\n\n"
            "Нажмите ⋮ → Поделиться",
            parse_mode='HTML'
        )

# ---------- КОМАНДА ОТМЕНА ----------
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❌ Расчёт отменён.\n"
        "Для нового расчёта нажмите /start",
        parse_mode='HTML'
    )
    return ConversationHandler.END

# ---------- ЗАПУСК ----------
def main():
    # Получаем токен из переменных окружения
    token = os.environ.get('BOT_TOKEN')
    
    if not token:
        print("❌ ОШИБКА: Не найден токен бота!")
        print("Добавьте переменную окружения BOT_TOKEN")
        return
    
    # Создаём приложение
    app = ApplicationBuilder().token(token).build()
    
    # Настройка разговора
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            LENGTH: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_length)],
            WIDTH: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_width)],
            MATERIAL: [CallbackQueryHandler(get_material)],
            TEXTURE: [CallbackQueryHandler(get_texture)],
            CORNERS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_corners)],
            LAMPS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_lamps)],
            PIPES: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_pipes)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(button_handler))
    
    print("🤖 Бот запущен и готов к работе!")
    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get('PORT', 10000)),
        webhook_url=os.environ.get('RENDER_EXTERNAL_URL', '') + '/webhook'
    )

if __name__ == '__main__':
    main()