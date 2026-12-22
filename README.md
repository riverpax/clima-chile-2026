# 🌦️ Clima en Chile — primer semestre 2026

Proyecto final (Solemne II) — *DataViz Python Lab: Construyendo Interfaces de Datos Interactivas*.

Aplicación web hecha con **Streamlit**. Obtiene por **API REST (GET)** las temperaturas y
precipitaciones diarias de 33 estaciones de la **DGAC** publicadas en
[datos.gob.cl](https://datos.gob.cl), las analiza con **pandas** y las muestra con
**matplotlib**.

**App publicada:** _(agregar aquí el link de Streamlit Community Cloud)_

## Pregunta que responde

¿Cómo varían la temperatura y la lluvia a lo largo de Chile durante el primer semestre de
2026, y qué factores geográficos (latitud, altitud, insularidad) explican esas diferencias?

## Estructura

```
solemne2/
├── app.py                     # Interfaz Streamlit (filtros, pestañas, gráficos)
├── requirements.txt
├── src/
│   ├── config.py              # Endpoint, IDs de los 12 recursos, colores
│   ├── api.py                 # Peticiones GET a la API con paginación y errores
│   ├── procesamiento.py       # Limpieza, unión, indicadores y hallazgos (pandas)
│   └── graficos.py            # Gráficos matplotlib (los usa la app y el informe)
├── tests/
│   └── test_proyecto.py       # Pruebas de limpieza y de la app con distintos filtros
└── informe/
    ├── generar_informe.py     # Crea el informe PDF con datos actualizados
    └── pruebas_usabilidad.csv # Resultados de las pruebas con usuarios
```

## Cómo ejecutarla en tu computador

Necesitas Python 3.10 o superior.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Se abre en `http://localhost:8501`. La primera carga tarda unos 20 segundos porque
descarga los 12 recursos desde la API. Después queda en caché durante una hora.

## Cómo usarla

- **Barra lateral:** filtra por zonas, estaciones y rango de meses. Todo se actualiza solo.
- **📊 Resumen:** indicadores clave, hallazgos automáticos y perfil térmico de norte a sur.
- **🌡️ Temperaturas:** evolución mensual, relación latitud-temperatura, mapa de calor y extremos.
- **🌧️ Precipitaciones:** lluvia por zona y estación, y detalle diario de una estación.
- **🔍 Comparar estaciones:** series diarias de hasta 5 estaciones.
- **📋 Datos:** tablas filtradas, descarga CSV y reporte de calidad.

## Fuente de datos

- DGAC — *Temperatura 1er Semestre 2026* y *Precipitación 1er semestre 2026* (datos.gob.cl).
- Endpoint: `https://datos.gob.cl/api/3/action/datastore_search?resource_id=<ID>&limit=1000&offset=<n>`

## Pruebas

```bash
python -m tests.test_proyecto
```

## Informe PDF

```bash
python -m informe.generar_informe --nombre "Nombre Apellido" --link "https://tu-app.streamlit.app"
```

## Póster

```bash
python -m poster.generar_poster --nombre "Nombre Apellido" --link "https://tu-app.streamlit.app"
```

Genera `poster/Poster_SolemneII.pdf` (A1 vertical, vectorial: sirve para imprimir en A1, A2 o A3).
Con `--link` agrega un código QR hacia la app; con `--captura imagen.png` reemplaza el esquema
de pestañas por una captura real de la app.
