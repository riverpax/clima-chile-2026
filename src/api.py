"""Conexión con la API REST de datos.gob.cl (CKAN).

Este módulo solo se encarga de pedir los datos por HTTP GET y devolverlos
como listas de diccionarios. No limpia ni transforma nada: de eso se
encarga procesamiento.py.
"""

import json

import requests

from src.config import TAMANO_PAGINA, TIMEOUT_SEGUNDOS, URL_API


class ErrorAPI(Exception):
    """Error al consultar la API de datos.gob.cl."""


def consultar_pagina(resource_id, offset=0, limite=TAMANO_PAGINA):
    """Hace una petición GET a la API y devuelve el bloque 'result'.

    Args:
        resource_id: identificador del recurso en datos.gob.cl.
        offset: desde qué registro empezar (para paginar).
        limite: cuántos registros pedir en esta llamada.

    Returns:
        dict con las claves 'records', 'fields' y 'total'.

    Raises:
        ErrorAPI: si hay problemas de red, de HTTP o la API responde error.
    """
    parametros = {"resource_id": resource_id, "limit": limite, "offset": offset}
    try:
        respuesta = requests.get(URL_API, params=parametros, timeout=TIMEOUT_SEGUNDOS)
    except requests.RequestException as error:
        raise ErrorAPI(f"No se pudo conectar con datos.gob.cl: {error}") from error

    if respuesta.status_code != 200:
        raise ErrorAPI(f"La API respondió con código HTTP {respuesta.status_code}")

    try:
        contenido = json.loads(respuesta.text)
    except json.JSONDecodeError as error:
        raise ErrorAPI("La respuesta de la API no es un JSON válido") from error

    if not contenido.get("success"):
        raise ErrorAPI(f"La API devolvió un error: {contenido.get('error')}")

    return contenido["result"]


def obtener_recurso(resource_id):
    """Descarga todos los registros de un recurso, paginando de a bloques.

    Returns:
        list[dict]: todos los registros del recurso.
    """
    registros = []
    offset = 0
    while True:
        resultado = consultar_pagina(resource_id, offset=offset)
        pagina = resultado["records"]
        registros.extend(pagina)
        offset += len(pagina)
        if not pagina or offset >= resultado["total"]:
            break
    return registros


def obtener_varios_recursos(recursos_por_mes):
    """Descarga varios recursos mensuales y marca cada registro con su mes.

    Args:
        recursos_por_mes: dict {numero_mes: resource_id}.

    Returns:
        list[dict]: registros de todos los meses juntos.
    """
    todos = []
    for mes, resource_id in recursos_por_mes.items():
        for registro in obtener_recurso(resource_id):
            registro["mes_recurso"] = mes
            todos.append(registro)
    return todos
