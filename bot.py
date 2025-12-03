import logging
import requests
import os
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

load_dotenv()

token_telegram = os.getenv("TELEGRAM_TOKEN") or os.getenv("TOKEN")
api_gemini = os.getenv("GEMINI_KEY")
exchange_api_key = os.getenv("EXCHANGE_KEY")

paises_latamerica = [
    "Argentina", "Bolivia", "Brasil", "Chile", "Colombia", "Costa Rica", "Cuba",
    "Ecuador", "El Salvador", "Guatemala", "Honduras", "México", "Nicaragua",
    "Panamá", "Paraguay", "Perú", "Puerto Rico", "República Dominicana", "Uruguay", "Venezuela"
]

banderas = {
    "Argentina": "🇦🇷", "Bolivia": "🇧🇴", "Brasil": "🇧🇷", "Chile": "🇨🇱", "Colombia": "🇨🇴",
    "Costa Rica": "🇨🇷", "Cuba": "🇨🇺", "Ecuador": "🇪🇨", "El Salvador": "🇸🇻", "Guatemala": "🇬🇹",
    "Honduras": "🇭🇳", "México": "🇲🇽", "Nicaragua": "🇳🇮", "Panamá": "🇵🇦", "Paraguay": "🇵🇾",
    "Perú": "🇵🇪", "Puerto Rico": "🇵🇷", "República Dominicana": "🇩🇴", "Uruguay": "🇺🇾", "Venezuela": "🇻🇪"
}

monedas = {
    "Argentina": "ARS", "Bolivia": "BOB", "Brasil": "BRL", "Chile": "CLP", "Colombia": "COP",
    "Costa Rica": "CRC", "Cuba": "CUP", "Ecuador": "USD", "El Salvador": "USD", "Guatemala": "GTQ",
    "Honduras": "HNL", "México": "MXN", "Nicaragua": "NIO", "Panamá": "USD", "Paraguay": "PYG",
    "Perú": "PEN", "Puerto Rico": "USD", "República Dominicana": "DOP", "Uruguay": "UYU", "Venezuela": "VES"
}

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

def generar_teclado_paises():
    keyboard = []
    fila = []
    for i, pais in enumerate(paises_latamerica):
        bandera = banderas.get(pais, "🏳️")
        texto_boton = f"{bandera} {pais}"
        fila.append(InlineKeyboardButton(texto_boton, callback_data=f"pais_{pais}"))
        if (i + 1) % 3 == 0:
            keyboard.append(fila)
            fila = []
    if fila:
        keyboard.append(fila)
    return InlineKeyboardMarkup(keyboard)

def generar_submenu(pais):
    keyboard = [
        [InlineKeyboardButton("ℹ️ Datos básicos", callback_data=f"info_{pais}")],
        [InlineKeyboardButton("💰 Cotización", callback_data=f"moneda_{pais}")],
        [InlineKeyboardButton("🤖 Preguntale a GEMINI", callback_data=f"ia_{pais}")],
        [InlineKeyboardButton("🔙 Volver", callback_data="volver")]
    ]
    return InlineKeyboardMarkup(keyboard)

def generar_teclado_volver():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Volver al menú", callback_data="volver")]])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    teclado = generar_teclado_paises()
    await update.message.reply_text("🌎 **Selecciona un país latinoamericano:**", reply_markup=teclado, parse_mode='Markdown')

# COMANDO LIMPIAR 
async def limpiar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    "Borra los últimos 10 mensajes del bot"
    chat_id = update.message.chat_id
    
    try:
        await update.message.delete()
    except:
        pass
    
    # Borra mensajes del bot
    for i in range(1, 11):
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=update.message.message_id - i)
        except:
            continue
    
    mensaje = await update.message.reply_text("✅ Chat limpio! Los mensajes del bot fueron eliminados.", parse_mode='Markdown')
    
    import asyncio
    await asyncio.sleep(5)
    await mensaje.delete()

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("pais_"):
        pais = data.replace("pais_", "")
        bandera = banderas.get(pais, "🏳️")
        submenu = generar_submenu(pais)
        await query.edit_message_text(f"{bandera} **{pais.upper()}**\n\n¿Qué información necesitas?", reply_markup=submenu, parse_mode='Markdown')

    elif data.startswith("info_"):
        pais = data.replace("info_", "")
        await mostrar_datos_basicos(query, pais)

    elif data.startswith("moneda_"):
        pais = data.replace("moneda_", "")
        await mostrar_cotizacion(query, pais)

    elif data.startswith("ia_"):
        pais = data.replace("ia_", "")
        await mostrar_recomendacion_ia(query, pais)

    elif data == "volver":
        # SOLUCIÓN: NO intentar editar mensaje eliminado
        teclado = generar_teclado_paises()
        try:
            # Intenta editar si el mensaje existe
            await query.edit_message_text("🌎 **Selecciona un país latinoamericano:**", reply_markup=teclado, parse_mode='Markdown')
        except:
            # Si falla, envía uno nuevo
            await query.message.reply_text("🌎 **Selecciona un país latinoamericano:**", reply_markup=teclado, parse_mode='Markdown')

async def mostrar_datos_basicos(query, pais):
    try:
        response = requests.get(f"https://restcountries.com/v3.1/name/{pais}")
        data = response.json()[0]
        bandera = banderas.get(pais, "🏳️")
        info = (
            f"{bandera} **{data['name']['common'].upper()}**\n\n"
            f"🏛️ **Capital:** {', '.join(data.get('capital', ['N/A']))}\n"
            f"👥 **Población:** {data.get('population', 0):,}\n"
            f"🗣️ **Idioma:** {', '.join(data.get('languages', {}).values())}\n"
            f"💵 **Moneda:** {', '.join(data.get('currencies', {}).keys())}\n"
            f"🌍 **Región:** {data.get('subregion', 'N/A')}"
        )
        flag_url = data['flags']['png']
        
        await query.message.reply_photo(photo=flag_url, caption=info, parse_mode='Markdown', reply_markup=generar_teclado_volver())
    except Exception:
        await query.message.reply_text(f"❌ Error al obtener datos de {pais}", reply_markup=generar_teclado_volver())

async def mostrar_cotizacion(query, pais):
    codigo_moneda = monedas.get(pais)
    if not codigo_moneda:
        await query.message.reply_text(f"❌ Sin datos de moneda para {pais}", reply_markup=generar_teclado_volver())
        return
    try:
        # URL EXCHANGE RATE API
        url = f"https://v6.exchangerate-api.com/v6/{exchange_api_key}/latest/USD"
        response = requests.get(url)
        data = response.json()
        if data.get('result') == 'success':
            tasa = data['conversion_rates'].get(codigo_moneda)
            if tasa:
                mensaje = f"💰 **Cotización en {pais}**\n\n1 USD = {tasa:.2f} {codigo_moneda}\n100 USD = {(100 * tasa):.2f} {codigo_moneda}"
                
                await query.message.reply_text(mensaje, parse_mode='Markdown', reply_markup=generar_teclado_volver())
            else:
                await query.message.reply_text(f"❌ No hay tasa para {codigo_moneda}", reply_markup=generar_teclado_volver())
        else:
            await query.message.reply_text("❌ Error en API de cotización", reply_markup=generar_teclado_volver())
    except Exception:
        await query.message.reply_text("❌ Error al consultar cotización", reply_markup=generar_teclado_volver())

async def mostrar_recomendacion_ia(query, pais):
    try:
        prompt = f"Dame 3 lugares turísticos poco conocidos pero increíbles en {pais}. Responde en español con emojis, sé conciso (máx 500 caracteres)."
        
        # URL GEMINI
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_gemini}"
        
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        response = requests.post(url, json=payload)
        data = response.json()
        
        if 'candidates' in data and data['candidates']:
            recomendacion = data['candidates'][0]['content']['parts'][0]['text']
            mensaje = f"🤖 **Gemini recomienda para {pais}** ✨\n\n{recomendacion}"
        
            await query.message.reply_text(mensaje, parse_mode='Markdown', reply_markup=generar_teclado_volver())
        else:
            error = data.get('error', {}).get('message', 'Error desconocido')
            await query.message.reply_text(f"❌ Error Gemini: {error}", reply_markup=generar_teclado_volver())
    except Exception:
        await query.message.reply_text("❌ Error al conectar con IA", reply_markup=generar_teclado_volver())

def main():

    app = Application.builder().token(token_telegram).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("limpiar", limpiar))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("🚀 Bot iniciado! Mostrando banderas en los botones.")
    app.run_polling()

if __name__ == '__main__':
    main()