# Documentos de los voluntarios (CI, antecedentes, CV)
# Revisa el archivo, lo guarda en la carpeta privada, lo borra y lo abre
# No usa tkinter ni la base de datos
# Cada persona tiene su subcarpeta dentro de config.CARPETA_DOCUMENTOS
# con el nombre cedula_apellido_nombre

import os
import re
import shutil
import subprocess
import sys
import unicodedata

import config

EXTENSIONES = (".pdf", ".jpg", ".jpeg", ".png")

# Primeros bytes de cada tipo de archivo para comprobar que un pdf sea pdf de verdad
FIRMAS = {
    ".pdf": (b"%PDF",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
}

# (clave en la base, nombre para mostrar, obligatorio)
TIPOS = [
    ("ci", "Cédula de identidad (ambos lados)", True),
    ("antecedentes", "Certificado de antecedentes", True),
    ("acuerdo_conducta", "Acuerdo de conducta firmado (opcional)", False),
    ("solicitud", "Solicitud de voluntariado (opcional)", False),
    ("cv", "Currículum (opcional)", False),
]
NOMBRES_TIPO = {clave: texto for clave, texto, _ in TIPOS}


def _limpio(texto):
    """Quita tildes y símbolos del texto"""
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")


def nombre_carpeta(cedula, apellido_paterno, nombres):
    """Arma el nombre de la carpeta con cédula, apellido y nombre"""
    primer_nombre = nombres.split()[0] if nombres.split() else ""
    partes = [_limpio(cedula), _limpio(apellido_paterno), _limpio(primer_nombre)]
    return "_".join(p for p in partes if p)


def ruta_carpeta(carpeta):
    return os.path.join(config.CARPETA_DOCUMENTOS, carpeta)


def revisar(ruta, obligatorio):
    """Devuelve vacío si el archivo sirve o el mensaje de error"""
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
    """Copia cada archivo a la carpeta de la persona (la crea si no existe)
    Devuelve un diccionario con el nombre de cada archivo guardado"""
    destino = ruta_carpeta(carpeta)
    if os.path.isdir(destino):
        shutil.rmtree(destino)  # restos de un registro anterior que falló
    os.makedirs(destino)
    try:
        os.chmod(destino, 0o700)  # en Linux solo el dueño puede entrar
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
    """Borra la carpeta de la persona, devuelve True si se borró"""
    destino = ruta_carpeta(carpeta)
    if not os.path.isdir(destino):
        return True
    shutil.rmtree(destino, ignore_errors=True)
    return not os.path.isdir(destino)


def ruta_archivo(carpeta, nombre_archivo):
    """Devuelve la ruta del archivo o None si no existe"""
    ruta = os.path.join(ruta_carpeta(carpeta), os.path.basename(nombre_archivo))
    return ruta if os.path.isfile(ruta) else None


def abrir(ruta):
    """Abre el archivo con el programa del sistema"""
    if sys.platform.startswith("win"):
        os.startfile(ruta)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", ruta])
    else:
        subprocess.Popen(["xdg-open", ruta])
