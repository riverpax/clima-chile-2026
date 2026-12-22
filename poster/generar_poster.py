"""Genera el póster del proyecto (PDF vectorial tamaño A1 vertical).

Uso (desde la carpeta del proyecto):
    python -m poster.generar_poster --nombre "Juan Pérez" --link "https://..." \
        [--captura ruta/a/captura_app.png]

- Con --link se agrega un código QR que abre la app publicada.
- Con --captura se muestra una captura real de la app; si no, un esquema de sus pestañas.
El PDF se puede imprimir en A1, A2 o A3 sin perder calidad.
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A1
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Frame, Image, KeepInFrame, Paragraph, Spacer, Table, TableStyle

from src import graficos
from src.api import obtener_varios_recursos
from src.config import COLORES_ZONA, RECURSOS_PRECIPITACION, RECURSOS_TEMPERATURA
from src.procesamiento import (generar_hallazgos, registros_a_dataframe,
                               relacion_latitud_temperatura, resumen_mensual_por_zona,
                               resumen_por_estacion, unir_temperatura_y_precipitacion)

CARPETA = Path(__file__).parent
CARPETA_FIGURAS = CARPETA / "figuras"
ANCHO, ALTO = A1
MARGEN = 2 * cm
AZUL = colors.HexColor("#1F3A5F")
AZUL_CLARO = colors.HexColor("#EAF0F6")
GRIS = colors.HexColor("#4A5560")

# Tamaños pensados para leerse a 1–1,5 m de distancia
E_SECCION = ParagraphStyle("seccion", fontName="Helvetica-Bold", fontSize=36, leading=42,
                           textColor=AZUL, spaceBefore=10, spaceAfter=14)
E_TEXTO = ParagraphStyle("texto", fontName="Helvetica", fontSize=22, leading=31,
                         textColor=colors.HexColor("#222222"), spaceAfter=12)
E_NOTA = ParagraphStyle("nota", parent=E_TEXTO, fontSize=17, leading=22, textColor=GRIS,
                        alignment=TA_CENTER, spaceAfter=18)
E_CELDA = ParagraphStyle("celda", parent=E_TEXTO, fontSize=20, leading=26, spaceAfter=0)
E_CELDA_BLANCA = ParagraphStyle("celda_blanca", parent=E_CELDA, textColor=colors.white,
                                fontName="Helvetica-Bold", alignment=TA_CENTER)


def num(valor, decimales=1):
    """Formatea un número al estilo chileno: 1.000,5"""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def imagen_de_figura(crear_figura, nombre, ancho):
    """Crea una figura con letras más grandes (para póster), la guarda y la devuelve escalada."""
    with plt.rc_context({"font.size": 12, "axes.titlesize": 15, "axes.labelsize": 13}):
        fig = crear_figura()
    CARPETA_FIGURAS.mkdir(exist_ok=True)
    ruta = CARPETA_FIGURAS / f"{nombre}.png"
    fig.savefig(ruta, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return imagen_escalada(ruta, ancho)


def imagen_escalada(ruta, ancho):
    imagen = Image(str(ruta))
    proporcion = imagen.imageHeight / imagen.imageWidth
    return Image(str(ruta), width=ancho, height=ancho * proporcion)


def tabla_simple(filas, anchos, color_primera_columna=AZUL):
    """Tabla de dos columnas: la primera con fondo de color y texto blanco."""
    celdas = [[Paragraph(a, E_CELDA_BLANCA), Paragraph(b, E_CELDA)] for a, b in filas]
    t = Table(celdas, colWidths=anchos)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), color_primera_columna),
        ("BACKGROUND", (1, 0), (1, -1), AZUL_CLARO),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -2), 4, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
    ]))
    return t


def dibujar_en_caja(canvas, contenido, x, y, ancho, alto):
    """Ubica una lista de elementos en un rectángulo, achicándolos si no caben."""
    marco = Frame(x, y, ancho, alto, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0, showBoundary=0)
    marco.addFromList([KeepInFrame(ancho, alto, contenido, mode="shrink")], canvas)


def codigo_qr(link, lado):
    widget = QrCodeWidget(link)
    x1, y1, x2, y2 = widget.getBounds()
    dibujo = Drawing(lado, lado, transform=[lado / (x2 - x1), 0, 0, lado / (y2 - y1), 0, 0])
    dibujo.add(widget)
    return dibujo


def cargar_datos():
    print("Consultando la API de datos.gob.cl…")
    temperaturas = registros_a_dataframe(obtener_varios_recursos(RECURSOS_TEMPERATURA))
    lluvias = registros_a_dataframe(obtener_varios_recursos(RECURSOS_PRECIPITACION))
    return unir_temperatura_y_precipitacion(temperaturas, lluvias)


def construir_poster(nombre, link, captura):
    df = cargar_datos()
    resumen = resumen_por_estacion(df)
    mensual = resumen_mensual_por_zona(df)
    relacion = relacion_latitud_temperatura(resumen)
    hallazgos = generar_hallazgos(df)
    lluviosa = resumen.loc[resumen["precipitacion_total"].idxmax()]
    fila_max = df.loc[df["t_max"].idxmax()]
    fila_min = df.loc[df["t_min"].idxmin()]

    salida = CARPETA / "Poster_SolemneII.pdf"
    c = Canvas(str(salida), pagesize=A1)
    c.setTitle("Póster — Clima en Chile, primer semestre 2026")
    c.setAuthor(nombre)
    ancho_util = ANCHO - 2 * MARGEN
    separacion = 1.6 * cm
    ancho_columna = (ancho_util - separacion) / 2
    x_izq = MARGEN
    x_der = MARGEN + ancho_columna + separacion

    # --- Encabezado -------------------------------------------------------
    alto_encabezado = 12 * cm
    c.setFillColor(AZUL)
    c.rect(0, ALTO - alto_encabezado, ANCHO, alto_encabezado, stroke=0, fill=1)
    # Franja con los colores de las zonas, de norte a sur
    zonas = list(COLORES_ZONA.values())
    for i, color in enumerate(zonas):
        c.setFillColor(colors.HexColor(color))
        c.rect(i * ANCHO / len(zonas), ALTO - alto_encabezado - 0.6 * cm,
               ANCHO / len(zonas), 0.6 * cm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 82)
    c.drawCentredString(ANCHO / 2, ALTO - 4.6 * cm, "Clima en Chile — primer semestre 2026")
    c.setFont("Helvetica", 34)
    c.drawCentredString(ANCHO / 2, ALTO - 6.9 * cm,
                        "Temperaturas y lluvias de 33 estaciones, de Arica a la Antártica, "
                        "con datos abiertos y Python")
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(ANCHO / 2, ALTO - 9.2 * cm, nombre)
    c.setFont("Helvetica", 24)
    c.drawCentredString(ANCHO / 2, ALTO - 10.6 * cm,
                        "Solemne II · Proyecto Final DataViz Python Lab · Unidad 3, Semana 13 · "
                        "Universidad San Sebastián")

    # --- Cifras clave -----------------------------------------------------
    cifras = [
        (f"{df['codigo'].nunique()}", "estaciones meteorológicas"),
        (num(len(df), 0), "registros diarios vía API"),
        (f"{num(relacion['pendiente'], 2)} °C", "por cada grado de latitud al sur"),
        (f"{num(lluviosa['precipitacion_total'], 0)} mm",
         f"de lluvia en {lluviosa['estacion']}"),
    ]
    alto_cifras = 6 * cm
    y_cifras = ALTO - alto_encabezado - 0.6 * cm - 1.4 * cm - alto_cifras
    ancho_cifra = (ancho_util - 3 * 1 * cm) / 4
    for i, (valor, texto) in enumerate(cifras):
        x = MARGEN + i * (ancho_cifra + 1 * cm)
        c.setFillColor(AZUL_CLARO)
        c.roundRect(x, y_cifras, ancho_cifra, alto_cifras, 18, stroke=0, fill=1)
        c.setFillColor(AZUL)
        c.setFont("Helvetica-Bold", 60)
        c.drawCentredString(x + ancho_cifra / 2, y_cifras + 2.9 * cm, valor)
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 21)
        c.drawCentredString(x + ancho_cifra / 2, y_cifras + 1.3 * cm, texto)

    # --- Zona central: dos columnas ---------------------------------------
    y_inferior_centro = 25 * cm
    y_superior_centro = y_cifras - 1.4 * cm
    alto_centro = y_superior_centro - y_inferior_centro

    izquierda = [
        Paragraph("1. Introducción", E_SECCION),
        Paragraph("Chile recorre más de 4.000 km de norte a sur y reúne climas muy distintos: "
                  "desierto, zona mediterránea, bosque lluvioso, Patagonia y Antártica. "
                  "<b>¿Cómo varían la temperatura y la lluvia a lo largo del país durante el "
                  "primer semestre de 2026, y qué factores geográficos lo explican?</b>", E_TEXTO),
        Paragraph("2. Datos y metodología", E_SECCION),
        Paragraph("Fuente: <b>Dirección General de Aeronáutica Civil (DGAC)</b>, conjuntos "
                  "<i>Temperatura</i> y <i>Precipitación 1er semestre 2026</i> publicados en "
                  "<b>datos.gob.cl</b> (12 recursos mensuales).", E_TEXTO),
        tabla_simple([
            ("1 · API", "Peticiones <b>GET</b> a la API CKAN con <i>requests</i>, paginación "
                        "y manejo de errores; respuestas en <b>JSON</b>."),
            ("2 · Limpieza", "<i>pandas</i>: encabezados estandarizados, textos a números, "
                             "latitud a decimal, unión temperatura + lluvia."),
            ("3 · Análisis", "Promedios, oscilación térmica, días con lluvia, zonas, "
                             "correlación y tendencia latitud–temperatura."),
            ("4 · Visualización", "Gráficos con <i>matplotlib</i> y app interactiva con "
                                  "<b>Streamlit</b>."),
        ], [7 * cm, ancho_columna - 7 * cm]),
        Spacer(1, 30),
        imagen_de_figura(lambda: graficos.grafico_mensual_por_zona(mensual, "precipitacion"),
                         "mensual_lluvia", ancho_columna),
        Paragraph("El norte casi no registra lluvia; el sur, la zona austral y las islas la "
                  "concentran.", E_NOTA),
    ]
    derecha = [
        Paragraph("3. Resultados", E_SECCION),
        imagen_de_figura(lambda: graficos.grafico_latitud_vs_temperatura(resumen, relacion),
                         "latitud", ancho_columna * 0.88),
        Paragraph(f"Relación negativa muy fuerte (r = {num(relacion['correlacion'], 2)}). Las islas "
                  "se alejan de la recta por el efecto del océano; Calama, por su altitud.", E_NOTA),
        imagen_de_figura(lambda: graficos.grafico_mensual_por_zona(mensual, "t_media"),
                         "mensual_temp", ancho_columna * 0.88),
        Paragraph("Todas las zonas se enfrían de enero a junio; menos las de influencia oceánica.",
                  E_NOTA),
    ]
    dibujar_en_caja(c, izquierda, x_izq, y_inferior_centro, ancho_columna, alto_centro)
    dibujar_en_caja(c, derecha, x_der, y_inferior_centro, ancho_columna, alto_centro)

    # --- Zona inferior: conclusiones y la aplicación -----------------------
    y_inferior = 4 * cm
    alto_inferior = y_inferior_centro - 1.2 * cm - y_inferior
    c.setFillColor(AZUL_CLARO)
    c.roundRect(MARGEN - 0.6 * cm, y_inferior - 0.6 * cm, ancho_util + 1.2 * cm,
                alto_inferior + 1.2 * cm, 20, stroke=0, fill=1)

    conclusiones = [Paragraph("4. Hallazgos y conclusiones", E_SECCION)]
    conclusiones += [Paragraph(f"• {h}", E_TEXTO) for h in hallazgos[:4]]
    conclusiones.append(Paragraph(
        f"• Extremos del semestre: <b>{num(fila_max['t_max'])} °C</b> en {fila_max['estacion']} "
        f"y <b>{num(fila_min['t_min'])} °C</b> en {fila_min['estacion']}.", E_TEXTO))
    conclusiones.append(Paragraph(
        "<b>Conclusión:</b> la latitud explica la mayor parte de la temperatura, pero la "
        "altitud, el océano y el relieve generan diferencias importantes.", E_TEXTO))

    ancho_app_texto = ancho_columna - (7.5 * cm if link else 0)
    aplicacion = [
        Paragraph("5. La aplicación", E_SECCION),
        Paragraph("App web en <b>Streamlit</b>: filtros por zona, estación y meses; todos los "
                  "gráficos, indicadores y tablas se actualizan al instante.", E_TEXTO),
    ]
    if captura:
        aplicacion.append(imagen_escalada(captura, ancho_app_texto * 0.95))
    else:
        aplicacion.append(tabla_simple([
            ("Resumen", "Indicadores clave y hallazgos automáticos"),
            ("Temperaturas", "Evolución, latitud, mapa de calor, extremos"),
            ("Precipitaciones", "Lluvia por zona, estación y día"),
            ("Comparar", "Series diarias de hasta 5 estaciones"),
            ("Datos", "Tablas filtradas y descarga CSV"),
        ], [6.5 * cm, ancho_app_texto - 6.5 * cm], color_primera_columna=colors.HexColor("#2E86AB")))
    aplicacion.append(Spacer(1, 16))
    aplicacion.append(Paragraph(
        "<font face='Courier'>pip install -r requirements.txt<br/>streamlit run app.py</font>",
        ParagraphStyle("cod", parent=E_TEXTO, fontSize=19, leading=25)))

    dibujar_en_caja(c, conclusiones, x_izq, y_inferior, ancho_columna, alto_inferior)
    if link:
        lado_qr = 6.5 * cm
        dibujar_en_caja(c, aplicacion, x_der, y_inferior, ancho_app_texto, alto_inferior)
        qr_y = y_inferior + alto_inferior - lado_qr - 3 * cm
        codigo_qr(link, lado_qr).drawOn(c, ANCHO - MARGEN - lado_qr, qr_y)
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 17)
        c.drawCentredString(ANCHO - MARGEN - lado_qr / 2, qr_y - 0.8 * cm, "Escanea y prueba la app")
    else:
        dibujar_en_caja(c, aplicacion, x_der, y_inferior, ancho_columna, alto_inferior)

    # --- Pie ----------------------------------------------------------------
    c.setFillColor(GRIS)
    c.setFont("Helvetica", 18)
    c.drawCentredString(ANCHO / 2, 1.6 * cm,
                        "Fuente: DGAC — datos.gob.cl  ·  Herramientas: Python, requests, json, "
                        "pandas, matplotlib y Streamlit")
    c.showPage()
    c.save()
    print(f"Póster generado: {salida}")


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description="Genera el póster de la Solemne II")
    argumentos.add_argument("--nombre", default="Nombre Apellido")
    argumentos.add_argument("--link", default="", help="URL de la app publicada (genera un QR)")
    argumentos.add_argument("--captura", default="", help="Imagen PNG/JPG de la app (opcional)")
    datos = argumentos.parse_args()
    construir_poster(datos.nombre, datos.link, datos.captura)
