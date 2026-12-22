"""Gráficos del proyecto hechos con matplotlib.

Cada función recibe datos ya procesados y devuelve una Figure, para que
la app de Streamlit (st.pyplot) y el informe PDF usen exactamente los mismos
gráficos.
"""

import matplotlib

matplotlib.use("Agg")  # backend sin ventanas: necesario en servidores

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from src.config import COLORES_ZONA, NOMBRES_MESES, ORDEN_ZONAS

# Estilo común para todos los gráficos
plt.rcParams.update({
    "figure.dpi": 110,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.titleweight": "bold",
    "axes.titlesize": 12,
    "font.size": 9,
})

ETIQUETAS_VARIABLE = {
    "t_max": "Temperatura máxima (°C)",
    "t_min": "Temperatura mínima (°C)",
    "t_media": "Temperatura media (°C)",
    "amplitud": "Oscilación térmica diaria (°C)",
    "precipitacion": "Precipitación (mm)",
}


def _leyenda_zonas(ax, zonas, ubicacion="lower right"):
    """Agrega una leyenda con el color de cada zona presente en el gráfico."""
    marcas = [Line2D([0], [0], marker="o", color="w", markersize=8,
                     markerfacecolor=COLORES_ZONA[z], label=z)
              for z in ORDEN_ZONAS if z in set(zonas)]
    ax.legend(handles=marcas, title="Zona", loc=ubicacion, fontsize=8, frameon=True,
              framealpha=0.9, edgecolor="none")


def grafico_perfil_norte_sur(resumen):
    """Rango de temperatura promedio (mín–máx) por estación, de norte a sur."""
    datos = resumen.dropna(subset=["t_media"]).iloc[::-1]  # norte arriba
    alto = max(3.0, 0.28 * len(datos) + 1)
    fig, ax = plt.subplots(figsize=(8, alto))
    colores = datos["zona"].astype(str).map(COLORES_ZONA)
    ax.hlines(datos["estacion"], datos["t_min_promedio"], datos["t_max_promedio"],
              color=colores, linewidth=5, alpha=0.55)
    ax.scatter(datos["t_media"], datos["estacion"], color=colores, s=30,
               zorder=3, edgecolor="white")
    ax.set_xlabel("Temperatura (°C) — barra: mínima a máxima promedio · punto: media")
    ax.set_title("Perfil térmico de Chile, de norte a sur")
    _leyenda_zonas(ax, datos["zona"].astype(str))
    fig.tight_layout()
    return fig


def grafico_latitud_vs_temperatura(resumen, relacion):
    """Dispersión latitud vs temperatura media, con la recta de tendencia."""
    datos = resumen.dropna(subset=["t_media"])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.scatter(datos["latitud"].abs(), datos["t_media"], s=45, edgecolor="white",
               c=datos["zona"].astype(str).map(COLORES_ZONA), zorder=3)
    # Para no saturar el gráfico, con muchas estaciones solo se rotulan las que
    # se alejan mucho de la tendencia (más de 3 °C), las islas y la Antártica.
    esperado = relacion["intercepto"] + relacion["pendiente"] * datos["latitud"].abs()
    destacada = (((datos["t_media"] - esperado).abs() > 3)
                 | datos["zona"].isin(["Antártica", "Insular"]))
    for _, fila in datos[destacada | (len(datos) <= 10)].iterrows():
        ax.annotate(fila["estacion"], (abs(fila["latitud"]), fila["t_media"]),
                    fontsize=7.5, xytext=(4, 4), textcoords="offset points")
    x = datos["latitud"].abs().sort_values()
    y = relacion["intercepto"] + relacion["pendiente"] * x
    ax.plot(x, y, "--", color="gray",
            label=f"Tendencia continental: {relacion['pendiente']:.2f} °C por grado "
                  f"(r = {relacion['correlacion']:.2f})")
    ax.set_xlabel("Latitud (grados sur)")
    ax.set_ylabel("Temperatura media (°C)")
    ax.set_title("A mayor latitud, menor temperatura")
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    fig.tight_layout()
    return fig


def grafico_serie_diaria(df, estaciones, variable="t_max", suavizar=True):
    """Evolución diaria de una variable para las estaciones elegidas."""
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for estacion in estaciones:
        serie = df[df["estacion"] == estacion].set_index("fecha")[variable].sort_index()
        if suavizar:
            serie = serie.rolling(7, min_periods=3, center=True).mean()
        ax.plot(serie.index, serie.values, linewidth=1.8, label=estacion)
    titulo = ETIQUETAS_VARIABLE.get(variable, variable)
    ax.set_title(f"{titulo} diaria" + (" (media móvil de 7 días)" if suavizar else ""))
    ax.set_ylabel(titulo)
    ax.set_xlabel("Fecha")
    ax.legend(fontsize=8, frameon=False, ncol=2)
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


def grafico_mensual_por_zona(mensual, variable="t_media"):
    """Promedio mensual de cada zona: líneas (temperatura) o barras (lluvia)."""
    fig, ax = plt.subplots(figsize=(9, 4.2))
    zonas = [z for z in ORDEN_ZONAS if z in set(mensual["zona"].astype(str))]
    meses = sorted(mensual["mes"].unique())
    if variable == "precipitacion":
        ancho = 0.8 / max(len(zonas), 1)
        for i, zona in enumerate(zonas):
            datos = mensual[mensual["zona"] == zona].set_index("mes").reindex(meses)
            posiciones = [m + (i - len(zonas) / 2) * ancho + ancho / 2 for m in meses]
            ax.bar(posiciones, datos[variable], width=ancho, color=COLORES_ZONA[zona], label=zona)
        ax.set_ylabel("Lluvia acumulada promedio por estación (mm)")
        ax.set_title("Lluvia mensual por zona")
    else:
        for zona in zonas:
            datos = mensual[mensual["zona"] == zona]
            ax.plot(datos["mes"], datos[variable], marker="o", linewidth=2,
                    color=COLORES_ZONA[zona], label=zona)
        ax.set_ylabel(ETIQUETAS_VARIABLE[variable])
        ax.set_title("Temperatura media mensual por zona")
    ax.set_xticks(meses, [NOMBRES_MESES[m] for m in meses])
    ax.legend(fontsize=8, frameon=False, ncol=2)
    fig.tight_layout()
    return fig


def grafico_lluvia_por_estacion(resumen):
    """Lluvia total del período por estación (barras horizontales)."""
    datos = resumen.sort_values("precipitacion_total")
    alto = max(3.0, 0.28 * len(datos) + 1)
    fig, ax = plt.subplots(figsize=(8, alto))
    ax.barh(datos["estacion"], datos["precipitacion_total"],
            color=datos["zona"].astype(str).map(COLORES_ZONA))
    for y, valor in enumerate(datos["precipitacion_total"]):
        ax.text(valor, y, f" {valor:.0f}", va="center", fontsize=7)
    ax.set_xlabel("Precipitación acumulada (mm)")
    ax.set_title("¿Dónde llovió más?")
    _leyenda_zonas(ax, datos["zona"].astype(str))
    fig.tight_layout()
    return fig


def grafico_mapa_calor(df, variable="t_media"):
    """Mapa de calor estación x mes (estaciones ordenadas de norte a sur)."""
    agregacion = "sum" if variable == "precipitacion" else "mean"
    tabla = df.pivot_table(index="estacion", columns="mes", values=variable, aggfunc=agregacion)
    orden = df.drop_duplicates("estacion").sort_values("latitud", ascending=False)["estacion"]
    tabla = tabla.reindex([e for e in orden if e in tabla.index])
    alto = max(3.0, 0.3 * len(tabla) + 1.2)
    fig, ax = plt.subplots(figsize=(8, alto))
    mapa = "Blues" if variable == "precipitacion" else "RdYlBu_r"
    imagen = ax.imshow(tabla.values, aspect="auto", cmap=mapa)
    ax.set_xticks(range(len(tabla.columns)), [NOMBRES_MESES[m][:3] for m in tabla.columns])
    ax.set_yticks(range(len(tabla.index)), tabla.index)
    ax.grid(False)
    for i in range(tabla.shape[0]):
        for j in range(tabla.shape[1]):
            valor = tabla.values[i, j]
            if valor == valor:  # descarta NaN
                ax.text(j, i, f"{valor:.0f}", ha="center", va="center", fontsize=6.5)
    unidad = "mm" if variable == "precipitacion" else "°C"
    fig.colorbar(imagen, ax=ax, label=unidad, shrink=0.8)
    ax.set_title(f"{ETIQUETAS_VARIABLE[variable]} por mes y estación")
    fig.tight_layout()
    return fig


def grafico_lluvia_diaria(df, estacion):
    """Lluvia diaria (barras) y acumulada (línea) de una estación."""
    datos = df[df["estacion"] == estacion].sort_values("fecha")
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(datos["fecha"], datos["precipitacion"], color="#2E86AB", width=1, label="Diaria")
    ax.set_ylabel("Lluvia diaria (mm)")
    ax2 = ax.twinx()
    ax2.plot(datos["fecha"], datos["precipitacion"].fillna(0).cumsum(), color="#D1495B",
             linewidth=2, label="Acumulada")
    ax2.set_ylabel("Lluvia acumulada (mm)")
    ax2.grid(False)
    ax.set_title(f"Lluvia en {estacion}")
    lineas = ax.get_legend_handles_labels()
    lineas2 = ax2.get_legend_handles_labels()
    ax.legend(lineas[0] + lineas2[0], lineas[1] + lineas2[1], loc="upper left", frameon=False)
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig
