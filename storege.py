import json
import os
from datetime import datetime

CARPETA_HISTORIAL = "historial"


def _asegurar_carpeta():
    if not os.path.exists(CARPETA_HISTORIAL):
        os.makedirs(CARPETA_HISTORIAL)


def guardar_sesion(datos: dict, nombre_archivo: str = None) -> str:
    """
    Guarda un diccionario (escenario, mensajes, evaluaciones, etc.) en un archivo JSON.
    Devuelve la ruta del archivo guardado.
    """
    _asegurar_carpeta()
    if not nombre_archivo:
        marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"sesion_{marca_tiempo}.json"

    ruta = os.path.join(CARPETA_HISTORIAL, nombre_archivo)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    return ruta


def cargar_sesion(nombre_archivo: str) -> dict:
    """
    Carga y devuelve el diccionario guardado en un archivo JSON de la carpeta historial/.
    """
    ruta = os.path.join(CARPETA_HISTORIAL, nombre_archivo)
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def listar_sesiones() -> list[str]:
    """
    Devuelve la lista de archivos .json guardados en historial/ (del más reciente al más antiguo).
    """
    _asegurar_carpeta()
    archivos = [f for f in os.listdir(CARPETA_HISTORIAL) if f.endswith(".json")]
    return sorted(archivos, reverse=True)