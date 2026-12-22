"""Pruebas automáticas del proyecto.

Ejecutar desde la carpeta del proyecto con:  python -m tests.test_proyecto

1. Pruebas unitarias de las funciones de limpieza (sin internet).
2. Pruebas de la app completa con distintas combinaciones de filtros
   (usa la API real y el simulador oficial de Streamlit, AppTest).
"""

from streamlit.testing.v1 import AppTest

from src.procesamiento import asignar_zona, latitud_a_decimal, registros_a_dataframe


def probar_limpieza():
    assert abs(latitud_a_decimal("33° 26' 42'' S") - (-33.445)) < 0.001
    assert latitud_a_decimal("texto inválido") is None
    assert asignar_zona("180005", -18.35) == "Norte Grande"
    assert asignar_zona("270001", -27.15) == "Insular"
    assert asignar_zona("950001", -62.19) == "Antártica"

    # Dos meses con encabezados distintos deben quedar en las mismas columnas
    registros = [
        {"_id": 1, "CODIGO NACIONAL": "1", "NOMBRE DE ESTACION": "A", "ANO": "2026",
         "MES": "1", "DIA": "1", "Tdeg MINIMA": "10", "Tdeg MAXIMA": ""},
        {"_id": 2, "CODIGO NACIONAL": "1", "NOMBRE DE LA ESTACION": "A", "ANO": "2026",
         "MES": "6", "DIA": "1", "Tdeg MINIMA": "2", "Tdeg MAXIMA": "8"},
    ]
    df = registros_a_dataframe(registros)
    assert list(df["estacion"]) == ["A", "A"]
    assert df["t_max"].isna().sum() == 1  # el texto vacío queda como faltante
    print("OK  limpieza")


def probar_app():
    app = AppTest.from_file("../app.py", default_timeout=180).run()
    assert not app.exception, app.exception
    print("OK  app con todos los datos")

    app.sidebar.multiselect[0].set_value(["Norte Grande"]).run()
    assert not app.exception, app.exception
    print("OK  filtro una zona")

    app.sidebar.multiselect[1].set_value(["Arica"]).run()
    assert not app.exception, app.exception
    print("OK  filtro una sola estación")

    app.sidebar.select_slider[0].set_value(("Marzo", "Marzo")).run()
    assert not app.exception, app.exception
    print("OK  filtro un solo mes")

    app.sidebar.multiselect[0].set_value([]).run()
    assert not app.exception, app.exception
    assert app.warning, "Debe advertir cuando no hay datos"
    print("OK  sin zonas -> mensaje de advertencia")


if __name__ == "__main__":
    probar_limpieza()
    probar_app()
    print("Todas las pruebas pasaron.")
