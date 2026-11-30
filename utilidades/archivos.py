# Copia la foto elegida a la carpeta imagenes/actividades

import os
import re
import shutil

from PIL import Image

CARPETA_FOTOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "imagenes", "actividades")
EXTENSIONES = (".jpg", ".jpeg", ".png")
TAMANO_MAX = 5 * 1024 * 1024  # 5 MB


def revisar_foto(ruta):
    """Devuelve vacío si la imagen sirve o el mensaje de error"""
    if not ruta:
        return ""
    if not os.path.isfile(ruta):
        return "No se encontró el archivo elegido."
    if not ruta.lower().endswith(EXTENSIONES):
        return "La foto debe ser JPG o PNG."
    if os.path.getsize(ruta) > TAMANO_MAX:
        return "La foto pesa más de 5 MB. Elige una más liviana."
    try:
        with Image.open(ruta) as imagen:
            imagen.verify()
    except Exception:
        return "El archivo no es una imagen válida."
    return ""


def guardar_foto(ruta, nombre_actividad, carpeta=CARPETA_FOTOS):
    """Copia la foto con un nombre limpio y devuelve ese nombre
    Si ya existe uno igual le agrega un número"""
    base = re.sub(r"[^a-z0-9]+", "_", nombre_actividad.lower()).strip("_") or "actividad"
    extension = os.path.splitext(ruta)[1].lower().replace(".jpeg", ".jpg")
    os.makedirs(carpeta, exist_ok=True)
    nombre, numero = base + extension, 2
    while os.path.exists(os.path.join(carpeta, nombre)):
        nombre = f"{base}_{numero}{extension}"
        numero += 1
    shutil.copyfile(ruta, os.path.join(carpeta, nombre))
    return nombre
