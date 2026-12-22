"""Limpieza, transformación y análisis de los datos climáticos con pandas.

Flujo general:
    registros crudos (API) -> DataFrame limpio -> tablas de resumen -> hallazgos
"""

import re

import pandas as pd

from src.config import NOMBRES_CORTOS, NOMBRES_MESES, ORDEN_ZONAS

# Estaciones ubicadas en islas: no siguen el patrón continental norte-sur
CODIGOS_INSULARES = {"270001", "330031"}  # Isla de Pascua y Juan Fernández

# Umbral meteorológico estándar para considerar un "día con lluvia"
UMBRAL_DIA_LLUVIA_MM = 1.0


# ---------------------------------------------------------------------------
# 1. Limpieza
# ---------------------------------------------------------------------------

def _nombre_estandar(columna):
    """Traduce el nombre de una columna original a un nombre estándar.

    Los archivos mensuales no usan siempre los mismos encabezados
    (ej.: 'NOMBRE DE ESTACION' vs 'NOMBRE DE LA ESTACION'), así que se
    reconocen por palabras clave.
    """
    col = columna.strip().upper()
    reglas = [
        ("CODIGO", "codigo"),
        ("NOMBRE", "estacion"),
        ("LATITUD", "latitud_texto"),
        ("ALTITUD", "altitud"),
        ("MINIMA", "t_min"),
        ("MAXIMA", "t_max"),
        ("PRECIPITACION", "precipitacion"),
        ("ANO", "anio"),
        ("MES_RECURSO", "mes_recurso"),
        ("MES", "mes"),
        ("DIA", "dia"),
    ]
    for clave, estandar in reglas:
        if clave in col:
            return estandar
    return columna


def latitud_a_decimal(texto):
    """Convierte una latitud tipo "33° 26' 42'' S" a grados decimales (-33.445).

    Devuelve None si el texto no tiene el formato esperado.
    """
    if not isinstance(texto, str):
        return None
    partes = re.findall(r"\d+", texto)
    if len(partes) < 3:
        return None
    grados, minutos, segundos = (int(p) for p in partes[:3])
    decimal = grados + minutos / 60 + segundos / 3600
    return -decimal if "S" in texto.upper() else decimal


def asignar_zona(codigo, latitud):
    """Clasifica una estación en una zona geográfica de Chile."""
    if codigo in CODIGOS_INSULARES:
        return "Insular"
    lat = abs(latitud)
    if lat >= 60:
        return "Antártica"
    if lat < 26:
        return "Norte Grande"
    if lat < 32:
        return "Norte Chico"
    if lat < 38:
        return "Zona Central"
    if lat < 44:
        return "Zona Sur"
    return "Zona Austral"


def registros_a_dataframe(registros):
    """Convierte la lista de registros de la API en un DataFrame con columnas estándar."""
    # Se estandarizan las claves de cada registro ANTES de armar el DataFrame,
    # así dos encabezados distintos de meses diferentes terminan en una sola columna.
    normalizados = [
        {_nombre_estandar(clave): valor for clave, valor in registro.items() if clave != "_id"}
        for registro in registros
    ]
    df = pd.DataFrame(normalizados)
    df["codigo"] = df["codigo"].astype(str).str.strip()
    # Nombre corto (ciudad); si la estación es nueva, se usa el nombre original
    nombre_original = df["estacion"].astype(str).str.split().str.join(" ")
    df["estacion"] = df["codigo"].map(NOMBRES_CORTOS).fillna(nombre_original)
    df["estacion_dgac"] = nombre_original
    for columna in ["anio", "mes", "dia", "altitud", "t_min", "t_max", "precipitacion"]:
        if columna in df.columns:
            # errors="coerce": los textos vacíos o inválidos quedan como NaN
            df[columna] = pd.to_numeric(df[columna], errors="coerce")
    df["fecha"] = pd.to_datetime(
        dict(year=df["anio"], month=df["mes"], day=df["dia"]), errors="coerce"
    )
    return df.dropna(subset=["fecha"])


def unir_temperatura_y_precipitacion(df_temp, df_prec):
    """Une ambas fuentes por estación y fecha, y agrega columnas derivadas."""
    claves = ["codigo", "fecha"]
    df = pd.merge(
        df_temp[["codigo", "estacion", "latitud_texto", "altitud", "fecha", "t_min", "t_max"]],
        df_prec[claves + ["precipitacion"]],
        on=claves,
        how="outer",
    )
    # Completa los datos fijos de cada estación (nombre, latitud, altitud)
    fijos = (df_temp.dropna(subset=["latitud_texto"])
             .drop_duplicates("codigo")
             .set_index("codigo")[["estacion", "latitud_texto", "altitud"]])
    for columna in fijos.columns:
        df[columna] = df["codigo"].map(fijos[columna]).fillna(df[columna])

    df["latitud"] = df["latitud_texto"].apply(latitud_a_decimal)
    df["zona"] = [asignar_zona(c, l) for c, l in zip(df["codigo"], df["latitud"])]
    df["zona"] = pd.Categorical(df["zona"], categories=ORDEN_ZONAS, ordered=True)
    df["mes"] = df["fecha"].dt.month
    df["nombre_mes"] = df["mes"].map(NOMBRES_MESES)

    # Una mínima mayor que la máxima es un error de registro: se descartan ambas
    inconsistente = df["t_min"] > df["t_max"]
    df.loc[inconsistente, ["t_min", "t_max"]] = None

    df["t_media"] = (df["t_min"] + df["t_max"]) / 2
    df["amplitud"] = df["t_max"] - df["t_min"]
    df["dia_lluvia"] = df["precipitacion"] >= UMBRAL_DIA_LLUVIA_MM
    return df.sort_values(["latitud", "fecha"], ascending=[False, True]).reset_index(drop=True)


def reporte_calidad(df):
    """Resume cuántos datos faltan por variable (para transparentar la limpieza)."""
    variables = ["t_min", "t_max", "precipitacion"]
    total = len(df)
    return pd.DataFrame({
        "Variable": variables,
        "Registros válidos": [int(df[v].notna().sum()) for v in variables],
        "Faltantes": [int(df[v].isna().sum()) for v in variables],
        "% faltante": [round(df[v].isna().mean() * 100, 2) for v in variables],
    }).assign(**{"Total registros": total})


# ---------------------------------------------------------------------------
# 2. Análisis
# ---------------------------------------------------------------------------

def resumen_por_estacion(df):
    """Indicadores climáticos por estación, ordenados de norte a sur."""
    resumen = df.groupby(["codigo", "estacion"], observed=True).agg(
        zona=("zona", "first"),
        latitud=("latitud", "first"),
        altitud=("altitud", "first"),
        t_media=("t_media", "mean"),
        t_max_promedio=("t_max", "mean"),
        t_min_promedio=("t_min", "mean"),
        t_max_absoluta=("t_max", "max"),
        t_min_absoluta=("t_min", "min"),
        amplitud_media=("amplitud", "mean"),
        precipitacion_total=("precipitacion", "sum"),
        dias_lluvia=("dia_lluvia", "sum"),
    ).reset_index()
    return resumen.sort_values("latitud", ascending=False).round(1).reset_index(drop=True)


def resumen_mensual_por_zona(df):
    """Temperatura media y lluvia acumulada promedio por estación, por zona y mes."""
    por_estacion_mes = df.groupby(["zona", "codigo", "mes"], observed=True).agg(
        t_media=("t_media", "mean"), precipitacion=("precipitacion", "sum")
    ).reset_index()
    return por_estacion_mes.groupby(["zona", "mes"], observed=True).agg(
        t_media=("t_media", "mean"), precipitacion=("precipitacion", "mean")
    ).round(1).reset_index()


def relacion_latitud_temperatura(resumen):
    """Correlación y pendiente (°C por grado de latitud) en estaciones continentales.

    Se excluyen las islas, porque su clima depende del océano y no de la latitud.
    """
    continental = resumen[resumen["zona"] != "Insular"].dropna(subset=["t_media"])
    if len(continental) < 3:  # con menos de 3 puntos no tiene sentido una tendencia
        return {"correlacion": float("nan"), "pendiente": float("nan"),
                "intercepto": float("nan")}
    x = continental["latitud"].abs()
    y = continental["t_media"]
    correlacion = x.corr(y)
    pendiente = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    intercepto = y.mean() - pendiente * x.mean()
    return {"correlacion": correlacion, "pendiente": pendiente, "intercepto": intercepto}


def dias_extremos(df, n=5, mas_calidos=True):
    """Los n registros diarios más cálidos (t_max) o más fríos (t_min)."""
    columna = "t_max" if mas_calidos else "t_min"
    ordenado = df.dropna(subset=[columna]).sort_values(columna, ascending=not mas_calidos)
    return ordenado.head(n)[["fecha", "estacion", "zona", columna]].reset_index(drop=True)


def generar_hallazgos(df):
    """Redacta los principales hallazgos con cifras calculadas desde los datos.

    Returns:
        list[str]: frases listas para mostrar en la app o en el informe.
    """
    resumen = resumen_por_estacion(df).dropna(subset=["t_media"])
    if len(resumen) < 2:
        return ["Selecciona al menos dos estaciones para comparar y obtener hallazgos."]
    hallazgos = []

    rel = relacion_latitud_temperatura(resumen)
    if pd.notna(rel["correlacion"]):
        hallazgos.append(
            f"La temperatura media baja aprox. {abs(rel['pendiente']):.2f} °C por cada "
            f"grado de latitud hacia el sur (correlación r = {rel['correlacion']:.2f} "
            "en estaciones continentales)."
        )

    calida = resumen.loc[resumen["t_media"].idxmax()]
    fria = resumen.loc[resumen["t_media"].idxmin()]
    hallazgos.append(
        f"La estación más cálida en promedio fue {calida['estacion']} "
        f"({calida['t_media']:.1f} °C) y la más fría {fria['estacion']} "
        f"({fria['t_media']:.1f} °C): una diferencia de "
        f"{calida['t_media'] - fria['t_media']:.1f} °C."
    )

    amplia = resumen.loc[resumen["amplitud_media"].idxmax()]
    hallazgos.append(
        f"La mayor oscilación térmica diaria se dio en {amplia['estacion']} "
        f"({amplia['amplitud_media']:.1f} °C entre la mínima y la máxima, en promedio), "
        f"una estación a {amplia['altitud']:.0f} m de altitud."
    )

    lluviosa = resumen.loc[resumen["precipitacion_total"].idxmax()]
    secas = resumen[resumen["precipitacion_total"] < 1]
    hallazgos.append(
        f"{lluviosa['estacion']} acumuló la mayor lluvia del período "
        f"({lluviosa['precipitacion_total']:.0f} mm en {lluviosa['dias_lluvia']:.0f} días con lluvia), "
        f"mientras {len(secas)} estaciones registraron menos de 1 mm en total."
    )

    mensual = df.groupby("mes")["t_media"].mean()
    if len(mensual) >= 2:
        hallazgos.append(
            f"A nivel nacional la temperatura media pasó de {mensual.iloc[0]:.1f} °C en "
            f"{NOMBRES_MESES[mensual.index[0]]} a {mensual.iloc[-1]:.1f} °C en "
            f"{NOMBRES_MESES[mensual.index[-1]]}, reflejando la transición de verano a invierno."
        )
    return hallazgos
