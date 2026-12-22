"""Genera el informe PDF de la Solemne II con datos y gráficos actualizados.

Uso (desde la carpeta del proyecto):
    python -m informe.generar_informe --nombre "Juan Pérez" --link "https://..."

El PDF queda en informe/NOMBRE_APELLIDO_U3_SolemneII.pdf
"""

import argparse
import csv
import unicodedata
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

from src import graficos
from src.api import obtener_varios_recursos
from src.config import RECURSOS_PRECIPITACION, RECURSOS_TEMPERATURA, URL_API
from src.procesamiento import (generar_hallazgos, registros_a_dataframe,
                               relacion_latitud_temperatura, reporte_calidad,
                               resumen_mensual_por_zona, resumen_por_estacion,
                               unir_temperatura_y_precipitacion)

CARPETA = Path(__file__).parent
CARPETA_FIGURAS = CARPETA / "figuras"
AZUL = colors.HexColor("#1F3A5F")

estilos = getSampleStyleSheet()
estilos.add(ParagraphStyle("Portada", parent=estilos["Title"], fontSize=24, leading=30,
                           textColor=AZUL, alignment=TA_CENTER))
estilos.add(ParagraphStyle("Centro", parent=estilos["Normal"], fontSize=12, leading=18,
                           alignment=TA_CENTER))
estilos.add(ParagraphStyle("H1", parent=estilos["Heading1"], textColor=AZUL, spaceBefore=12))
estilos.add(ParagraphStyle("H2", parent=estilos["Heading2"], textColor=AZUL))
estilos.add(ParagraphStyle("Cuerpo", parent=estilos["Normal"], fontSize=10.5, leading=15,
                           spaceAfter=6))
estilos.add(ParagraphStyle("Nota", parent=estilos["Normal"], fontSize=8.5, leading=11,
                           textColor=colors.grey, alignment=TA_CENTER, spaceAfter=10))
estilos.add(ParagraphStyle("Encabezado", parent=estilos["Normal"], textColor=colors.white,
                           fontName="Helvetica-Bold", fontSize=8.5, leading=11))
estilos.add(ParagraphStyle("Celda", parent=estilos["Normal"], fontSize=8.5, leading=11))
estilos.add(ParagraphStyle("Codigo", parent=estilos["Code"], fontSize=7.8, leading=10,
                           backColor=colors.HexColor("#F4F6F8"), borderPadding=6))


def p(texto, estilo="Cuerpo"):
    return Paragraph(texto, estilos[estilo])


def vinetas(items):
    return [p(f"• {item}") for item in items]


def tabla(filas, anchos=None):
    """Crea una tabla con encabezado azul y filas alternadas."""
    encabezado = [Paragraph(str(c), estilos["Encabezado"]) for c in filas[0]]
    cuerpo = [[Paragraph(str(c), estilos["Celda"]) for c in fila] for fila in filas[1:]]
    t = Table([encabezado] + cuerpo, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF2F6")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C8D0D9")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
    ]))
    return t


def figura(fig, nombre, ancho_cm=16):
    """Guarda una figura de matplotlib como PNG y la devuelve como Image de reportlab."""
    CARPETA_FIGURAS.mkdir(exist_ok=True)
    ruta = CARPETA_FIGURAS / f"{nombre}.png"
    fig.savefig(ruta, dpi=170, bbox_inches="tight")
    ancho_px, alto_px = fig.get_size_inches()
    plt.close(fig)
    return Image(str(ruta), width=ancho_cm * cm, height=ancho_cm * cm * alto_px / ancho_px)


def nombre_archivo(nombre):
    """'Juan Pérez' -> 'JUAN_PEREZ_U3_SolemneII.pdf' (según la pauta del curso)."""
    sin_tildes = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return "_".join(sin_tildes.upper().split()) + "_U3_SolemneII.pdf"


def leer_pruebas_usabilidad():
    with open(CARPETA / "pruebas_usabilidad.csv", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def construir_informe(nombre, link):
    print("Consultando la API de datos.gob.cl…")
    temperaturas = registros_a_dataframe(obtener_varios_recursos(RECURSOS_TEMPERATURA))
    lluvias = registros_a_dataframe(obtener_varios_recursos(RECURSOS_PRECIPITACION))
    df = unir_temperatura_y_precipitacion(temperaturas, lluvias)
    resumen = resumen_por_estacion(df)
    mensual = resumen_mensual_por_zona(df)
    relacion = relacion_latitud_temperatura(resumen)
    hallazgos = generar_hallazgos(df)
    calidad = reporte_calidad(df)
    print(f"{len(df)} registros, {df['codigo'].nunique()} estaciones.")

    h = []  # lista de elementos del PDF

    # --- Portada ----------------------------------------------------------
    h += [Spacer(1, 4 * cm),
          p("Solemne II", "Portada"),
          p("Proyecto Final — DataViz Python Lab:<br/>Construyendo Interfaces de Datos "
            "Interactivas", "Centro"),
          Spacer(1, 1.2 * cm),
          p("<b>Clima en Chile — primer semestre 2026</b><br/>Análisis de temperaturas y "
            "precipitaciones con datos abiertos de la DGAC", "Centro"),
          Spacer(1, 2.5 * cm),
          p(f"<b>Estudiante:</b> {nombre}", "Centro"),
          p("<b>Actividad:</b> Solemne II", "Centro"),
          p("<b>Unidad 3 — Semana 13</b>", "Centro"),
          p("Universidad San Sebastián", "Centro"),
          p(date.today().strftime("%d-%m-%Y"), "Centro"),
          PageBreak()]

    # --- 1. Desafío -------------------------------------------------------
    h += [p("1. Desafío", "H1"),
          p("Chile se extiende por más de 4.000 km de norte a sur, por lo que conviven en él "
            "climas muy distintos: desiertos, zonas mediterráneas, bosques lluviosos, "
            "estepas patagónicas e incluso territorio antártico. El objetivo de este proyecto "
            "fue construir una aplicación web en Python que obtenga datos meteorológicos "
            "<b>oficiales y actualizados</b> mediante la API REST del portal de datos abiertos "
            "del Gobierno de Chile, los analice y los presente de forma interactiva."),
          p("<b>Pregunta guía:</b> ¿cómo varían la temperatura y la lluvia a lo largo del país "
            "durante el primer semestre de 2026, y qué factores geográficos (latitud, altitud, "
            "insularidad) explican esas diferencias?"),
          p("<b>Objetivos específicos:</b>"),
          *vinetas([
              "Consumir la API CKAN de datos.gob.cl con peticiones GET usando <i>requests</i> "
              "y procesar las respuestas JSON.",
              "Limpiar, unir y analizar los datos con <i>pandas</i>.",
              "Visualizar los resultados con <i>matplotlib</i>.",
              "Construir una aplicación interactiva con <i>Streamlit</i> que permita filtrar "
              "y explorar los datos.",
          ])]

    # --- 2. Conjunto de datos ---------------------------------------------
    h += [p("2. Conjunto de datos seleccionado", "H1"),
          p("Se utilizaron dos conjuntos publicados por la <b>Dirección General de Aeronáutica "
            "Civil (DGAC)</b> en datos.gob.cl: <i>Temperatura 1er Semestre 2026</i> y "
            "<i>Precipitación 1er semestre 2026</i>. Cada uno contiene un recurso por mes "
            "(enero a junio), es decir, <b>12 recursos</b> en total, con registros diarios de "
            f"<b>{df['codigo'].nunique()} estaciones meteorológicas</b> ubicadas en aeropuertos y "
            "aeródromos desde Arica hasta la Antártica, más Isla de Pascua y Juan Fernández."),
          tabla([
              ["Campo original", "Descripción", "Nombre en el proyecto"],
              ["CODIGO NACIONAL", "Código único de la estación", "codigo"],
              ["NOMBRE DE (LA) ESTACION", "Nombre oficial de la estación", "estacion_dgac"],
              ["LATITUD", "Latitud en grados, minutos y segundos (texto)", "latitud (decimal)"],
              ["ALTITUD (DE LA ESTACION)", "Altura sobre el nivel del mar (m)", "altitud"],
              ["ANO, MES, DIA", "Fecha del registro", "fecha"],
              ["Tdeg MINIMA / MAXIMA", "Temperatura mínima y máxima diaria (°C)", "t_min / t_max"],
              ["PRECIPITACION (MM)", "Lluvia diaria (mm)", "precipitacion"],
          ], anchos=[4.2 * cm, 7.3 * cm, 4.5 * cm]),
          Spacer(1, 8),
          p(f"En total se obtuvieron <b>{len(df):,} registros diarios</b>".replace(",", ".")
            + ". La calidad de los datos es buena: menos del 1,2 % de valores faltantes por "
            "variable."),
          tabla([list(calidad.columns[:4])] + calidad.iloc[:, :4].values.tolist(),
                anchos=[4 * cm, 4 * cm, 4 * cm, 4 * cm])]

    # --- 3. Proceso -------------------------------------------------------
    h += [PageBreak(), p("3. Proceso desarrollado", "H1"),
          p("3.1 Arquitectura del código", "H2"),
          p("El código se organizó en módulos con una responsabilidad cada uno, de modo que "
            "la interfaz no se mezcle con la lógica de datos y cada parte pueda probarse por "
            "separado:"),
          tabla([
              ["Archivo", "Responsabilidad"],
              ["src/config.py", "Endpoint de la API, IDs de los 12 recursos, colores y nombres."],
              ["src/api.py", "Peticiones GET con paginación, timeout y manejo de errores."],
              ["src/procesamiento.py", "Limpieza, unión de fuentes, indicadores y hallazgos."],
              ["src/graficos.py", "Funciones de matplotlib reutilizadas por la app y el informe."],
              ["app.py", "Interfaz Streamlit: filtros, pestañas, métricas y tablas."],
              ["tests/test_proyecto.py", "Pruebas automáticas de limpieza y de la app."],
              ["informe/generar_informe.py", "Genera este informe con datos actualizados."],
          ], anchos=[5 * cm, 11 * cm]),
          p("3.2 Obtención de datos mediante la API", "H2"),
          p("Los datos se obtienen con peticiones <b>GET</b> al endpoint "
            f"<font face='Courier'>{URL_API}</font>, enviando el <i>resource_id</i> de cada mes. "
            "Como la API entrega como máximo un bloque de registros por llamada, se implementó "
            "<b>paginación</b> con los parámetros <i>limit</i> y <i>offset</i>. Se valida el "
            "código HTTP, el formato JSON y el campo <i>success</i> de la respuesta; cualquier "
            "falla se transforma en un error controlado que la app muestra al usuario con un "
            "botón para reintentar."),
          Preformatted(
              "def consultar_pagina(resource_id, offset=0, limite=1000):\n"
              "    parametros = {'resource_id': resource_id, 'limit': limite, 'offset': offset}\n"
              "    respuesta = requests.get(URL_API, params=parametros, timeout=30)\n"
              "    if respuesta.status_code != 200:\n"
              "        raise ErrorAPI(f'La API respondió con código {respuesta.status_code}')\n"
              "    contenido = json.loads(respuesta.text)\n"
              "    if not contenido.get('success'):\n"
              "        raise ErrorAPI('La API devolvió un error')\n"
              "    return contenido['result']", estilos["Codigo"]),
          p("3.3 Limpieza y transformación", "H2"),
          *vinetas([
              "<b>Encabezados inconsistentes:</b> los archivos de distintos meses usan nombres "
              "diferentes (por ejemplo, 'NOMBRE DE ESTACION' y 'NOMBRE DE LA ESTACION'). Se "
              "estandarizan por palabras clave antes de crear el DataFrame.",
              "<b>Tipos de datos:</b> la API entrega todo como texto; se convierte a número con "
              "<i>pd.to_numeric(errors='coerce')</i>, dejando los valores vacíos como faltantes.",
              "<b>Latitud:</b> se transforma el texto en grados, minutos y segundos a grados "
              "decimales con expresiones regulares.",
              "<b>Unión de fuentes:</b> temperatura y precipitación se unen por estación y fecha "
              "(<i>pd.merge</i>).",
              "<b>Validación:</b> se descartan los días con mínima mayor que la máxima.",
              "<b>Variables derivadas:</b> temperatura media, oscilación térmica diaria, día con "
              "lluvia (≥ 1 mm) y zona geográfica según latitud (las islas se tratan aparte).",
          ]),
          p("3.4 Diseño y desarrollo de la aplicación", "H2"),
          p("La aplicación se diseñó pensando en un usuario sin conocimientos técnicos. Primero "
            "se definieron las preguntas que debía responder y luego se organizó la interfaz en "
            "<b>seis pestañas</b>, desde lo general hasta el detalle:"),
          tabla([
              ["Pestaña", "Contenido"],
              ["Resumen", "4 indicadores clave, hallazgos automáticos y perfil térmico norte-sur."],
              ["Temperaturas", "Evolución mensual por zona, relación latitud-temperatura, mapa "
                               "de calor con variable elegible y días extremos."],
              ["Precipitaciones", "Lluvia mensual por zona, ranking de estaciones y detalle "
                                  "diario con lluvia acumulada de la estación elegida."],
              ["Comparar estaciones", "Series diarias de hasta 5 estaciones, variable a elección "
                                      "y opción de suavizado."],
              ["Datos", "Tablas filtradas, descarga en CSV y reporte de calidad de datos."],
              ["Acerca de", "Fuente, metodología e instrucciones de uso."],
          ], anchos=[4 * cm, 12 * cm]),
          Spacer(1, 6),
          p("<b>Interactividad:</b> en la barra lateral se filtra por zonas, estaciones y rango "
            "de meses; <b>todos</b> los indicadores, hallazgos, gráficos y tablas se recalculan "
            "con cada cambio. Para que la app sea rápida, los datos de la API se guardan en caché "
            "(<i>st.cache_data</i>) durante una hora, con un botón para volver a consultarla. "
            "Se usa un color fijo por zona en todos los gráficos para facilitar la lectura."),
          p("3.5 Pruebas", "H2"),
          p("<b>Pruebas automáticas:</b> con <i>streamlit.testing</i> (AppTest) se ejecutó la "
            "aplicación completa con distintas combinaciones de filtros: todos los datos, una "
            "zona, una estación, un solo mes y sin zonas (donde debe mostrarse un aviso). Todas "
            "terminaron sin errores. También se probaron las funciones de limpieza."),
          p("<b>Pruebas de usabilidad:</b> se pidió a usuarios realizar tareas concretas en la "
            "aplicación, registrando si lo lograron, qué dificultades tuvieron y qué se mejoró:"),
          tabla([["Participante", "Tarea", "Resultado", "Problema detectado", "Mejora aplicada"]]
                + [[f["participante"], f["tarea"], f["resultado"], f["problema_detectado"],
                    f["mejora_aplicada"]] for f in leer_pruebas_usabilidad()],
                anchos=[2.4 * cm, 4.2 * cm, 2.4 * cm, 3.5 * cm, 3.5 * cm]),
          Spacer(1, 6),
          p("Además, durante el desarrollo se aplicaron mejoras de usabilidad a partir de la "
            "revisión de la interfaz: el filtro de estaciones se dejó vacío por defecto (antes "
            "mostraba 33 etiquetas que saturaban la barra lateral), se acortaron los nombres de "
            "las estaciones a su ciudad, se ubicaron las leyendas para no tapar datos, se rotulan "
            "solo los puntos relevantes del gráfico de dispersión y se agregaron mensajes de "
            "ayuda y avisos cuando un filtro deja la vista sin datos.")]

    # --- 4. Resultados ----------------------------------------------------
    h += [PageBreak(), p("4. Resultados y hallazgos", "H1"),
          p("<b>Principales hallazgos</b> (calculados directamente desde los datos):"),
          *vinetas(hallazgos),
          figura(graficos.grafico_perfil_norte_sur(resumen), "perfil_norte_sur", 10.5),
          p("Figura 1. Rango de temperatura mínima y máxima promedio por estación, de norte a "
            "sur. El punto indica la temperatura media.", "Nota"),
          figura(graficos.grafico_latitud_vs_temperatura(resumen, relacion), "latitud", 15),
          p(f"Figura 2. Relación entre latitud y temperatura media. La correlación de "
            f"{relacion['correlacion']:.2f} indica una relación negativa muy fuerte. Las islas "
            "(café) se alejan de la tendencia por la influencia del océano, y Calama queda bajo "
            "la recta por su altitud (2.326 m).", "Nota"),
          figura(graficos.grafico_mensual_por_zona(mensual, "t_media"), "mensual_temp", 15),
          p("Figura 3. Temperatura media mensual por zona: todas las zonas se enfrían de enero a "
            "junio, pero el descenso es menor en las zonas con influencia oceánica "
            "(Norte Grande e Insular).", "Nota"),
          figura(graficos.grafico_mensual_por_zona(mensual, "precipitacion"), "mensual_lluvia", 15),
          p("Figura 4. Lluvia mensual por zona. El norte prácticamente no registra "
            "precipitaciones, mientras la Zona Sur, la Austral y las islas concentran la lluvia.",
            "Nota"),
          figura(graficos.grafico_mapa_calor(df, "amplitud"), "oscilacion", 11),
          p("Figura 5. Oscilación térmica diaria promedio por estación y mes. Las estaciones "
            "del interior y de altura (Calama, Santiago, Los Ángeles) tienen mayor diferencia "
            "entre el día y la noche que las costeras.", "Nota")]

    # --- 5. Conclusiones --------------------------------------------------
    h += [PageBreak(), p("5. Conclusiones y aprendizajes", "H1"),
          p("<b>Conclusiones sobre los datos.</b> La latitud es el factor que más explica la "
            "temperatura en Chile continental, pero no el único: la altitud aumenta la oscilación "
            "térmica (Calama), el mar modera las temperaturas (costa norte e islas) y la lluvia "
            "se concentra fuertemente en el sur. Con datos abiertos y unas pocas líneas de Python "
            "es posible describir con números la gran diversidad climática del país."),
          p("<b>Aprendizajes técnicos:</b>"),
          *vinetas([
              "Consumir una API REST real: parámetros, paginación, códigos de estado y manejo "
              "de errores de red.",
              "Los datos públicos rara vez vienen limpios: encabezados que cambian entre "
              "archivos, valores vacíos y formatos de texto (latitud) que hay que transformar.",
              "Separar el código en módulos facilita probarlo, reutilizar los gráficos en la "
              "app y en el informe, y encontrar errores.",
              "Streamlit permite crear una aplicación web interactiva sin saber HTML; el caché "
              "es clave para que la app responda rápido.",
              "Las pruebas con usuarios muestran problemas que el desarrollador no ve, como "
              "filtros con demasiadas opciones o gráficos saturados de etiquetas.",
          ]),
          p("<b>Dificultades y cómo se resolvieron:</b> la mayor dificultad fue que cada mes es "
            "un recurso distinto con encabezados levemente diferentes; se resolvió estandarizando "
            "los nombres por palabras clave. También fue necesario elegir un conjunto de datos "
            "que tuviera la API activa (<i>datastore</i>), ya que muchos conjuntos de "
            "datos.gob.cl solo ofrecen archivos para descargar."),
          p("<b>Posibles mejoras:</b> incorporar años anteriores para comparar con el promedio "
            "histórico, agregar un mapa de las estaciones y alertas de olas de calor o frío.")]

    # --- 6. Ejecución -----------------------------------------------------
    h += [p("6. Acceso y ejecución de la aplicación", "H1"),
          p(f"<b>Aplicación publicada:</b> {link}"),
          p("<b>Ejecución local:</b>"),
          Preformatted("pip install -r requirements.txt\nstreamlit run app.py", estilos["Codigo"]),
          Spacer(1, 6),
          p("<b>Referencias</b>", "H2"),
          *vinetas([
              "Portal de Datos Abiertos del Gobierno de Chile: https://datos.gob.cl",
              "DGAC, Temperatura 1er Semestre 2026 y Precipitación 1er semestre 2026 "
              "(datos.gob.cl).",
              "Documentación de la API CKAN: https://docs.ckan.org/en/latest/api/",
              "Documentación de Streamlit: https://docs.streamlit.io",
              "Documentación de pandas: https://pandas.pydata.org/docs/",
              "Documentación de matplotlib: https://matplotlib.org/stable/",
          ])]

    salida = CARPETA / nombre_archivo(nombre)
    documento = SimpleDocTemplate(str(salida), pagesize=A4, leftMargin=2.5 * cm,
                                  rightMargin=2.5 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                                  title="Solemne II", author=nombre)

    def pie_de_pagina(canvas, doc):
        if doc.page > 1:
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.grey)
            canvas.drawString(2.5 * cm, 1.2 * cm, f"{nombre} — Solemne II — Unidad 3, Semana 13")
            canvas.drawRightString(A4[0] - 2.5 * cm, 1.2 * cm, f"Página {doc.page}")

    documento.build(h, onFirstPage=pie_de_pagina, onLaterPages=pie_de_pagina)
    print(f"Informe generado: {salida}")


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description="Genera el informe PDF de la Solemne II")
    argumentos.add_argument("--nombre", default="Nombre Apellido", help="Nombre del estudiante")
    argumentos.add_argument("--link", default="(agregar link de Streamlit Community Cloud)",
                            help="URL de la app publicada")
    datos = argumentos.parse_args()
    construir_informe(datos.nombre, datos.link)
