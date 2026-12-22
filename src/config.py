"""Configuración central del proyecto: endpoints y recursos de datos.gob.cl.

Los datos provienen de la Dirección General de Aeronáutica Civil (DGAC),
publicados en el portal de datos abiertos del Gobierno de Chile.
Cada mes es un "recurso" distinto dentro del portal (plataforma CKAN),
por lo que se guardan sus identificadores por mes.
"""

# Endpoint de la API CKAN del portal datos.gob.cl
URL_API = "https://datos.gob.cl/api/3/action/datastore_search"

# Cantidad de registros pedidos por cada llamada (paginación)
TAMANO_PAGINA = 1000

# Segundos máximos de espera por respuesta de la API
TIMEOUT_SEGUNDOS = 30

# Recursos de "Temperatura 1er Semestre 2026" (DGAC), uno por mes
RECURSOS_TEMPERATURA = {
    1: "2039eed5-8922-41ea-94c3-cf732211aa2f",
    2: "0e09cfde-128c-4725-84fe-ab71af96af28",
    3: "d89603fe-8c42-46c1-8d0e-cb0c2c150ca2",
    4: "e6fde89b-503f-4c3b-9cd4-b693dffaa06c",
    5: "cbed4c40-5724-4d1c-820a-6106094e79e4",
    6: "bf40f518-cbd7-4228-8023-2213b1b34fc3",
}

# Recursos de "Precipitación 1er semestre 2026" (DGAC), uno por mes
RECURSOS_PRECIPITACION = {
    1: "0abd8648-98ba-4b2b-9d5e-e9b83740c730",
    2: "cc82873a-ce90-420e-878f-93e2ee34c928",
    3: "782fc524-decf-4812-aa6f-12b4ca3514f7",
    4: "252f58aa-bc55-45c0-9660-0b7d2f0d9796",
    5: "019da271-5a1c-420f-9081-bee37d0c56f6",
    6: "67847b70-e434-4ebc-951e-5ae95bc5e621",
}

NOMBRES_MESES = {
    1: "Enero", 2: "Febrero", 3: "Marzo",
    4: "Abril", 5: "Mayo", 6: "Junio",
}

# Orden geográfico de las zonas, de norte a sur
ORDEN_ZONAS = ["Norte Grande", "Norte Chico", "Zona Central", "Zona Sur",
               "Zona Austral", "Antártica", "Insular"]

# Un color fijo por zona, para que todos los gráficos sean consistentes
COLORES_ZONA = {
    "Norte Grande": "#D1495B",
    "Norte Chico": "#EDAE49",
    "Zona Central": "#66A182",
    "Zona Sur": "#2E86AB",
    "Zona Austral": "#4F5D95",
    "Antártica": "#8DA9C4",
    "Insular": "#9C6644",
}

# Nombres cortos (ciudad) para que los gráficos sean legibles.
# Clave: código nacional de la estación DGAC.
NOMBRES_CORTOS = {
    "180005": "Arica", "200006": "Iquique", "220002": "Calama",
    "230001": "Antofagasta", "270001": "Isla de Pascua", "270008": "Caldera",
    "290004": "La Serena", "330007": "Valparaíso (Rodelillo)",
    "330019": "Santiago (Tobalaba)", "330020": "Santiago (Quinta Normal)",
    "330021": "Santiago (Pudahuel)", "330030": "Santo Domingo",
    "330031": "Juan Fernández", "340031": "Curicó", "360011": "Chillán",
    "360019": "Concepción", "370033": "Los Ángeles", "380013": "Temuco",
    "390006": "Valdivia", "400009": "Osorno", "410005": "Puerto Montt",
    "430002": "Futaleufú", "430004": "Alto Palena", "450001": "Puerto Aysén",
    "450004": "Coyhaique", "450005": "Balmaceda", "460001": "Chile Chico",
    "470001": "Cochrane", "510005": "Puerto Natales", "520006": "Punta Arenas",
    "530005": "Porvenir", "550001": "Puerto Williams", "950001": "Antártica (Base Frei)",
}
