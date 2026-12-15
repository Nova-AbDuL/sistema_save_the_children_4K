# Documentos de los voluntarios
import os
import re
import shutil
import subprocess
import sys
import unicodedata

import config

EXTENSIONES = (".pdf", ".jpg", ".jpeg", ".png")

FIRMAS = {
    ".pdf": (b"%PDF",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
}

TIPOS = [
    ("ci", "Cédula de identidad (ambos lados)", True),
    ("antecedentes", "Certificado de antecedentes", True),
    ("acuerdo_conducta", "Acuerdo de conducta firmado (opcional)", False),
    ("solicitud", "Solicitud de voluntariado (opcional)", False),
    ("cv", "Currículum (opcional)", False),
]
NOMBRES_TIPO = {clave: texto for clave, texto, _ in TIPOS}


def _limpio(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")


def nombre_carpeta(cedula, apellido_paterno, nombres):
    primer_nombre = nombres.split()[0] if nombres.split() else ""
    partes = [_limpio(cedula), _limpio(apellido_paterno), _limpio(primer_nombre)]
    return "_".join(p for p in partes if p)


def ruta_carpeta(carpeta):
    return os.path.join(config.CARPETA_DOCUMENTOS, carpeta)


def revisar(ruta, obligatorio):
    if not ruta:
        return "Este documento es obligatorio. Elige un archivo." if obligatorio else ""
    if not os.path.isfile(ruta):
        return "No se encontró el archivo elegido."
    extension = os.path.splitext(ruta)[1].lower()
    if extension not in EXTENSIONES:
        return "Solo se aceptan archivos PDF, JPG o PNG."
    if os.path.getsize(ruta) > config.TAMANO_MAX_DOCUMENTO:
        return "El archivo pesa más de 3 MB. Elige uno más liviano."
    try:
        with open(ruta, "rb") as archivo:
            inicio = archivo.read(8)
    except OSError:
        return "No se pudo leer el archivo."
    if not any(inicio.startswith(firma) for firma in FIRMAS[extension]):
        return "El archivo no es un " + extension[1:].upper().replace("JPEG", "JPG") + " válido."
    return ""


def guardar(rutas, carpeta):
    destino = ruta_carpeta(carpeta)
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    os.makedirs(destino)
    try:
        os.chmod(destino, 0o700)
    except OSError:
        pass
    guardados = {}
    for tipo, ruta in rutas.items():
        extension = os.path.splitext(ruta)[1].lower().replace(".jpeg", ".jpg")
        nombre = tipo + extension
        shutil.copyfile(ruta, os.path.join(destino, nombre))
        guardados[tipo] = nombre
    return guardados


def borrar_carpeta(carpeta):
    destino = ruta_carpeta(carpeta)
    if not os.path.isdir(destino):
        return True
    shutil.rmtree(destino, ignore_errors=True)
    return not os.path.isdir(destino)


def ruta_archivo(carpeta, nombre_archivo):
    ruta = os.path.join(ruta_carpeta(carpeta), os.path.basename(nombre_archivo))
    return ruta if os.path.isfile(ruta) else None


def abrir(ruta):
    if sys.platform.startswith("win"):
        os.startfile(ruta)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", ruta])
    else:
        subprocess.Popen(["xdg-open", ruta])
