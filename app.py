"""Clima en Chile — 1er semestre 2026.

Aplicación Streamlit que consulta la API de datos.gob.cl (datos de la DGAC),
analiza temperaturas y precipitaciones diarias de 33 estaciones y las presenta
de forma interactiva.

Ejecutar con:  streamlit run app.py
"""

from datetime import datetime

import matplotlib.pyplot as plt
import streamlit as st

from src import graficos
from src.api import ErrorAPI, obtener_varios_recursos
from src.config import (NOMBRES_MESES, ORDEN_ZONAS, RECURSOS_PRECIPITACION,
                        RECURSOS_TEMPERATURA, URL_API)
from src.procesamiento import (dias_extremos, generar_hallazgos, registros_a_dataframe,
                               relacion_latitud_temperatura, reporte_calidad,
                               resumen_mensual_por_zona, resumen_por_estacion,
                               unir_temperatura_y_precipitacion)

st.set_page_config(page_title="Clima en Chile 2026", page_icon="🌦️", layout="wide")

COLUMNAS_TABLA = {
    "fecha": "Fecha", "estacion": "Estación", "zona": "Zona", "latitud": "Latitud",
    "altitud": "Altitud (m)", "t_min": "T° mínima", "t_max": "T° máxima",
    "t_media": "T° media", "amplitud": "Oscilación", "precipitacion": "Lluvia (mm)",
}
COLUMNAS_RESUMEN = {
    "estacion": "Estación", "zona": "Zona", "latitud": "Latitud", "altitud": "Altitud (m)",
    "t_media": "T° media", "t_max_promedio": "Máx. prom.", "t_min_promedio": "Mín. prom.",
    "t_max_absoluta": "Máx. absoluta", "t_min_absoluta": "Mín. absoluta",
    "amplitud_media": "Oscilación media", "precipitacion_total": "Lluvia total (mm)",
    "dias_lluvia": "Días con lluvia",
}


# ---------------------------------------------------------------------------
# Carga de datos
# ---------------------------------------------------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def cargar_datos():
    """Consulta la API (12 recursos) y devuelve el DataFrame limpio y la hora de carga."""
    temperaturas = registros_a_dataframe(obtener_varios_recursos(RECURSOS_TEMPERATURA))
    lluvias = registros_a_dataframe(obtener_varios_recursos(RECURSOS_PRECIPITACION))
    df = unir_temperatura_y_precipitacion(temperaturas, lluvias)
    return df, datetime.now().strftime("%d-%m-%Y %H:%M")


def mostrar(figura):
    """Muestra una figura de matplotlib en Streamlit y libera su memoria."""
    st.pyplot(figura, width="stretch")
    plt.close(figura)


def tabla_bonita(df, columnas):
    """Devuelve solo las columnas indicadas, con nombres legibles y fechas sin hora."""
    tabla = df[list(columnas)].copy()
    if "fecha" in tabla.columns:
        tabla["fecha"] = tabla["fecha"].dt.date
    return tabla.rename(columns=columnas)


try:
    with st.spinner("Consultando la API de datos.gob.cl… (la primera carga tarda ~20 s)"):
        datos, hora_carga = cargar_datos()
except ErrorAPI as error:
    st.error(f"No fue posible obtener los datos: {error}")
    if st.button("Reintentar"):
        st.rerun()
    st.stop()


# ---------------------------------------------------------------------------
# Barra lateral: filtros
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("🎛️ Filtros")
    zonas_disponibles = [z for z in ORDEN_ZONAS if z in set(datos["zona"].astype(str))]
    zonas = st.multiselect("Zonas geográficas", zonas_disponibles, default=zonas_disponibles,
                           help="Las zonas se ordenan de norte a sur.")

    estaciones_zona = (datos[datos["zona"].isin(zonas)]
                       .drop_duplicates("estacion")["estacion"].tolist())
    elegidas = st.multiselect("Estaciones", estaciones_zona,
                              placeholder="Todas las de las zonas elegidas",
                              help="Déjalo vacío para incluir todas las estaciones de las zonas.")
    estaciones = elegidas or estaciones_zona

    meses = list(NOMBRES_MESES.values())
    mes_inicio, mes_fin = st.select_slider("Período", options=meses,
                                           value=(meses[0], meses[-1]))
    numero_inicio = meses.index(mes_inicio) + 1
    numero_fin = meses.index(mes_fin) + 1

    st.divider()
    st.caption(f"Datos consultados a la API: {hora_carga}")
    if st.button("🔄 Volver a consultar la API", width="stretch"):
        cargar_datos.clear()
        st.rerun()

filtrado = datos[
    datos["estacion"].isin(estaciones)
    & datos["mes"].between(numero_inicio, numero_fin)
]

st.title("🌦️ Clima en Chile — primer semestre 2026")
st.caption("Temperaturas y precipitaciones diarias de las estaciones de la Dirección General "
           "de Aeronáutica Civil (DGAC), obtenidas en vivo desde la API de datos.gob.cl.")

if filtrado.empty:
    st.warning("No hay datos con los filtros elegidos. Selecciona al menos una zona y una estación.")
    st.stop()

resumen = resumen_por_estacion(filtrado)
mensual = resumen_mensual_por_zona(filtrado)

tab_resumen, tab_temp, tab_lluvia, tab_comparar, tab_datos, tab_info = st.tabs(
    ["📊 Resumen", "🌡️ Temperaturas", "🌧️ Precipitaciones",
     "🔍 Comparar estaciones", "📋 Datos", "ℹ️ Acerca de"]
)


# ---------------------------------------------------------------------------
# Pestaña 1: Resumen
# ---------------------------------------------------------------------------

with tab_resumen:
    fila_max = filtrado.loc[filtrado["t_max"].idxmax()]
    fila_min = filtrado.loc[filtrado["t_min"].idxmin()]
    lluviosa = resumen.loc[resumen["precipitacion_total"].idxmax()]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Temperatura media", f"{filtrado['t_media'].mean():.1f} °C",
              help="Promedio de (mínima + máxima) / 2 de todos los días y estaciones filtrados.")
    c2.metric("Máxima registrada", f"{fila_max['t_max']:.1f} °C",
              f"{fila_max['estacion']} · {fila_max['fecha']:%d-%m}", delta_color="off")
    c3.metric("Mínima registrada", f"{fila_min['t_min']:.1f} °C",
              f"{fila_min['estacion']} · {fila_min['fecha']:%d-%m}", delta_color="off")
    c4.metric("Estación más lluviosa", f"{lluviosa['precipitacion_total']:.0f} mm",
              lluviosa["estacion"], delta_color="off")

    st.subheader("💡 Hallazgos principales")
    st.caption("Se calculan automáticamente con los filtros actuales.")
    for hallazgo in generar_hallazgos(filtrado):
        st.markdown(f"- {hallazgo}")

    st.subheader("Perfil térmico de norte a sur")
    mostrar(graficos.grafico_perfil_norte_sur(resumen))


# ---------------------------------------------------------------------------
# Pestaña 2: Temperaturas
# ---------------------------------------------------------------------------

with tab_temp:
    st.subheader("¿Cómo cambia la temperatura mes a mes en cada zona?")
    mostrar(graficos.grafico_mensual_por_zona(mensual, "t_media"))
    st.caption("Todas las zonas se enfrían de enero a junio (paso de verano a invierno). "
               "Las islas y el Norte Grande, influenciados por el océano, cambian menos.")

    st.subheader("Latitud y temperatura")
    if resumen[resumen["zona"] != "Insular"]["estacion"].nunique() >= 3:
        relacion = relacion_latitud_temperatura(resumen)
        mostrar(graficos.grafico_latitud_vs_temperatura(resumen, relacion))
    else:
        st.info("Selecciona al menos 3 estaciones continentales para ver esta relación.")

    st.subheader("Mapa de calor por estación y mes")
    opciones_variable = {"Temperatura media": "t_media", "Temperatura máxima": "t_max",
                         "Temperatura mínima": "t_min", "Oscilación térmica": "amplitud"}
    elegida = st.radio("Variable", list(opciones_variable), horizontal=True)
    mostrar(graficos.grafico_mapa_calor(filtrado, opciones_variable[elegida]))

    col_calidos, col_frios = st.columns(2)
    with col_calidos:
        st.markdown("**🔥 Los 5 días más calurosos**")
        st.dataframe(tabla_bonita(dias_extremos(filtrado), {
            "fecha": "Fecha", "estacion": "Estación", "zona": "Zona", "t_max": "T° máx"}),
            hide_index=True, width="stretch")
    with col_frios:
        st.markdown("**🥶 Los 5 días más fríos**")
        st.dataframe(tabla_bonita(dias_extremos(filtrado, mas_calidos=False), {
            "fecha": "Fecha", "estacion": "Estación", "zona": "Zona", "t_min": "T° mín"}),
            hide_index=True, width="stretch")


# ---------------------------------------------------------------------------
# Pestaña 3: Precipitaciones
# ---------------------------------------------------------------------------

with tab_lluvia:
    st.subheader("Lluvia mensual por zona")
    mostrar(graficos.grafico_mensual_por_zona(mensual, "precipitacion"))
    st.caption("Promedio de la lluvia acumulada en el mes por las estaciones de cada zona. "
               "El norte casi no registra lluvia; el sur y las islas concentran la mayor parte.")

    st.subheader("Lluvia acumulada por estación")
    mostrar(graficos.grafico_lluvia_por_estacion(resumen))

    st.subheader("Detalle diario de una estación")
    estacion_lluvia = st.selectbox("Elige una estación", resumen["estacion"],
                                   index=int(resumen["precipitacion_total"].idxmax()))
    fila = resumen[resumen["estacion"] == estacion_lluvia].iloc[0]
    m1, m2, m3 = st.columns(3)
    m1.metric("Lluvia total", f"{fila['precipitacion_total']:.0f} mm")
    m2.metric("Días con lluvia (≥ 1 mm)", f"{fila['dias_lluvia']:.0f}")
    maximo_dia = filtrado[filtrado["estacion"] == estacion_lluvia]["precipitacion"].max()
    m3.metric("Día más lluvioso", f"{maximo_dia:.0f} mm")
    mostrar(graficos.grafico_lluvia_diaria(filtrado, estacion_lluvia))


# ---------------------------------------------------------------------------
# Pestaña 4: Comparar estaciones
# ---------------------------------------------------------------------------

with tab_comparar:
    st.subheader("Compara hasta 5 estaciones día a día")
    lista = resumen["estacion"].tolist()
    por_defecto = [e for e in ["Arica", "Santiago (Quinta Normal)", "Punta Arenas"] if e in lista]
    seleccion = st.multiselect("Estaciones a comparar", lista,
                               default=por_defecto or lista[:3], max_selections=5)
    col_a, col_b = st.columns([2, 1])
    variables = {"Temperatura máxima": "t_max", "Temperatura mínima": "t_min",
                 "Temperatura media": "t_media", "Oscilación térmica": "amplitud",
                 "Precipitación": "precipitacion"}
    variable = col_a.selectbox("Variable", list(variables))
    suavizar = col_b.toggle("Suavizar (7 días)",
                              help="Promedia cada día con los 3 anteriores y 3 siguientes", value=True)

    if seleccion:
        mostrar(graficos.grafico_serie_diaria(filtrado, seleccion, variables[variable], suavizar))
        comparacion = resumen[resumen["estacion"].isin(seleccion)]
        st.dataframe(tabla_bonita(comparacion, COLUMNAS_RESUMEN),
                     hide_index=True, width="stretch")
    else:
        st.info("Selecciona al menos una estación.")


# ---------------------------------------------------------------------------
# Pestaña 5: Datos
# ---------------------------------------------------------------------------

with tab_datos:
    st.subheader("Resumen por estación")
    st.dataframe(tabla_bonita(resumen, COLUMNAS_RESUMEN), hide_index=True,
                 width="stretch")
    st.download_button("⬇️ Descargar resumen (CSV)",
                       resumen.to_csv(index=False).encode("utf-8-sig"),
                       "resumen_estaciones.csv", "text/csv")

    st.subheader("Datos diarios filtrados")
    st.caption(f"{len(filtrado):,} registros".replace(",", "."))
    st.dataframe(tabla_bonita(filtrado, COLUMNAS_TABLA), hide_index=True,
                 width="stretch", height=350)
    st.download_button("⬇️ Descargar datos diarios (CSV)",
                       filtrado[list(COLUMNAS_TABLA)].to_csv(index=False).encode("utf-8-sig"),
                       "clima_diario_filtrado.csv", "text/csv")

    st.subheader("Calidad de los datos")
    st.dataframe(reporte_calidad(filtrado), hide_index=True)
    st.caption("Los valores vacíos de la fuente se dejan como faltantes y no se usan en los "
               "promedios. Los días con mínima mayor que la máxima se descartan.")


# ---------------------------------------------------------------------------
# Pestaña 6: Acerca de
# ---------------------------------------------------------------------------

with tab_info:
    st.subheader("Sobre este proyecto")
    st.markdown(f"""
**Pregunta:** ¿cómo varían la temperatura y la lluvia a lo largo de Chile
durante el primer semestre de 2026?

**Fuente:** Dirección General de Aeronáutica Civil (DGAC), conjuntos *Temperatura 1er
Semestre 2026* y *Precipitación 1er semestre 2026*, publicados en
[datos.gob.cl](https://datos.gob.cl).

**Cómo se obtienen los datos:** la app hace peticiones **GET** a la API CKAN del portal
(`{URL_API}`), una por cada mes y variable (12 recursos), paginando de a 1.000 registros.
La respuesta JSON se convierte a un DataFrame de pandas.

**Procesamiento:**
1. Se estandarizan los nombres de columnas (cambian entre meses).
2. Se convierten textos a números y la latitud (grados, minutos, segundos) a decimal.
3. Se unen temperatura y lluvia por estación y fecha.
4. Se clasifica cada estación en una zona geográfica y se calculan temperatura media,
   oscilación térmica y días con lluvia (≥ 1 mm).

**Cómo usar la app:** usa los filtros de la barra lateral (zonas, estaciones y período);
todos los gráficos, indicadores y tablas se actualizan solos.
""")
