from telegram import (
    Update,
    BotCommand,
)
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import asyncio
import pathlib
import os

from modifie_caratula import crear_pdf

albumes = {}
cola_pdf = asyncio.Queue()

TOKEN = "8812533826:AAGl2SHyphJTyZo42Ho4NM9MRCyZcyu_p3g"


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.clear()

    await update.message.reply_text("""
Comandos disponibles:

/tarea - Convertir imágenes en PDF de tarea
/hoja - Convertir imágenes en PDF de hoja de trabajo
/cancelar - Cancelar operación actual

Ejemplo:

/tarea
5
[envías las imágenes]
        """)


async def tarea(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.clear()

    context.user_data["tipo"] = "T"
    context.user_data["esperando_numero"] = True

    await update.message.reply_text("Ingresa el número de tarea.")


async def hoja(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.clear()

    context.user_data["tipo"] = "HT"
    context.user_data["esperando_numero"] = True

    await update.message.reply_text("Ingresa el número de hoja de trabajo.")


async def cancelar(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.clear()

    await update.message.reply_text("Operación cancelada.")


async def recibir_texto(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not context.user_data.get("esperando_numero"):
        return

    texto = update.message.text.strip()

    if not texto.isdigit():

        await update.message.reply_text("Debes ingresar un número.")

        return

    context.user_data["numero"] = int(texto)
    context.user_data["esperando_numero"] = False

    await update.message.reply_text("Perfecto.\n\nAhora envía el álbum de imágenes.")


async def recibir_foto(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if "tipo" not in context.user_data:

        await update.message.reply_text("Primero ejecuta /tarea o /hoja")

        return

    if "numero" not in context.user_data:

        await update.message.reply_text("Primero indica el número.")

        return

    grupo = update.message.media_group_id

    if not grupo:

        await update.message.reply_text("Debes enviar las imágenes como álbum.")

        return

    primer_mensaje = grupo not in albumes

    albumes.setdefault(grupo, [])

    albumes[grupo].append(
        (
            update.message,
            context.user_data.copy(),
            update.effective_chat.id,
        )
    )

    if primer_mensaje:

        asyncio.create_task(esperar_album_completo(grupo))


async def esperar_album_completo(
    grupo,
):
    await asyncio.sleep(2)

    datos = albumes.pop(grupo, [])

    if not datos:
        return

    await album_completo(datos)


async def album_completo(
    datos,
):
    mensajes = [x[0] for x in datos]

    user_data = datos[0][1]

    user_id = datos[0][2]

    grupo = mensajes[0].media_group_id

    carpeta = pathlib.Path(f"./imagenes/{grupo}")

    carpeta.mkdir(
        parents=True,
        exist_ok=True,
    )

    bot = mensajes[0].get_bot()

    await bot.send_message(
        chat_id=user_id,
        text=(f"📷 Imágenes recibidas " f"({len(mensajes)}).\n" f"Procesando..."),
    )

    for mensaje in mensajes:

        foto = mensaje.photo[-1]

        archivo = await foto.get_file()

        await archivo.download_to_drive(carpeta / f"{foto.file_unique_id}.jpg")

    tipo = user_data["tipo"]
    numero = user_data["numero"]

    nombre_pdf = f"[MB1G]202503386_{tipo}{numero}.pdf"

    result_path = f"./resultados/{nombre_pdf}"

    if tipo == "T":
        caratula = "./caratulas/c_tarea.pdf"
    else:
        caratula = "./caratulas/c_trabajo.pdf"

    await cola_pdf.put(
        {
            "user_id": user_id,
            "carpeta": str(carpeta),
            "pdf_path": caratula,
            "result_path": result_path,
        }
    )

    await bot.send_message(
        chat_id=user_id,
        text="📥 Trabajo agregado a la cola.",
    )


async def worker_pdf(bot):

    while True:

        trabajo = await cola_pdf.get()

        try:

            await bot.send_message(
                chat_id=trabajo["user_id"],
                text="🛠 Generando PDF...",
            )

            await asyncio.to_thread(
                crear_pdf,
                trabajo["carpeta"],
                trabajo["pdf_path"],
                trabajo["result_path"],
            )

            with open(
                trabajo["result_path"],
                "rb",
            ) as f:

                await bot.send_document(
                    chat_id=trabajo["user_id"],
                    document=f,
                    filename=os.path.basename(trabajo["result_path"]),
                )

            await bot.send_message(
                chat_id=trabajo["user_id"],
                text="✅ PDF generado.",
            )

        except Exception as e:

            print(e)

            await bot.send_message(
                chat_id=trabajo["user_id"],
                text=f"❌ Error:\n{e}",
            )

        finally:

            cola_pdf.task_done()


async def post_init(app):

    await app.bot.set_my_commands(
        [
            BotCommand(
                "start",
                "Menú principal",
            ),
            BotCommand(
                "tarea",
                "Crear tarea",
            ),
            BotCommand(
                "hoja",
                "Crear hoja de trabajo",
            ),
            BotCommand(
                "cancelar",
                "Cancelar operación",
            ),
        ]
    )

    pathlib.Path("./imagenes").mkdir(exist_ok=True)

    pathlib.Path("./resultados").mkdir(exist_ok=True)

    asyncio.create_task(worker_pdf(app.bot))


app = Application.builder().token(TOKEN).post_init(post_init).build()

app.add_handler(
    CommandHandler(
        "start",
        start,
    )
)

app.add_handler(
    CommandHandler(
        "tarea",
        tarea,
    )
)

app.add_handler(
    CommandHandler(
        "hoja",
        hoja,
    )
)

app.add_handler(
    CommandHandler(
        "cancelar",
        cancelar,
    )
)

app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        recibir_texto,
    )
)

app.add_handler(
    MessageHandler(
        filters.PHOTO,
        recibir_foto,
    )
)

app.run_polling()
