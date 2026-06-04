# import fitz
# from pathlib import Path


# def crear_pdf(carpeta: str, pdf_path: str, result_path: str) -> str:
#     pdf = fitz.open(pdf_path)

#     # Carpeta con imágenes
#     # imagenes = sorted(Path("./assets/").glob("*.png;" ))
#     # print(imagenes)

#     folder = Path(carpeta)
#     imagenes = (
#         list(folder.glob("*.png"))
#         + list(folder.glob("*.jpg"))
#         + list(folder.glob("*.jpeg"))
#     )

#     for imagen in imagenes:
#         # Obtener tamaño de la imagen
#         img = fitz.Pixmap(str(imagen))

#         width = img.width
#         height = img.height

#         # Crear página del mismo tamaño que la imagen
#         page = pdf.new_page(
#             width=width,
#             height=height,
#         )

#         # Insertar imagen ocupando toda la página
#         page.insert_image(
#             fitz.Rect(0, 0, width, height),
#             filename=str(imagen),
#         )

#     pdf.save(result_path)
#     pdf.close()

#     return result_path
import fitz
from pathlib import Path


def crear_pdf(carpeta: str, pdf_path: str, result_path: str) -> str:
    pdf = fitz.open(pdf_path)

    # Tomar tamaño de la primera página como referencia
    primera_pagina = pdf[0]
    page_width = primera_pagina.rect.width
    page_height = primera_pagina.rect.height

    padding = 10

    folder = Path(carpeta)
    imagenes = (
        list(folder.glob("*.png"))
        + list(folder.glob("*.jpg"))
        + list(folder.glob("*.jpeg"))
    )

    for imagen in sorted(imagenes):
        pix = fitz.Pixmap(str(imagen))

        img_width = pix.width
        img_height = pix.height

        # Área disponible dentro de la página
        max_width = page_width - (padding * 2)
        max_height = page_height - (padding * 2)

        # Escala necesaria para que quepa
        scale = min(
            max_width / img_width,
            max_height / img_height,
            1.0,  # evita agrandar imágenes pequeñas
        )

        final_width = img_width * scale
        final_height = img_height * scale

        # Centrar
        x0 = (page_width - final_width) / 2
        y0 = (page_height - final_height) / 2

        x1 = x0 + final_width
        y1 = y0 + final_height

        page = pdf.new_page(
            width=page_width,
            height=page_height,
        )

        page.insert_image(
            fitz.Rect(x0, y0, x1, y1),
            filename=str(imagen),
        )

    pdf.save(result_path)
    pdf.close()

    return result_path
