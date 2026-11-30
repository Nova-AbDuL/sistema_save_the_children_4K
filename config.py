# Configuración de la aplicación

DB_HOST = "localhost"
DB_PUERTO = 3306 
DB_USUARIO = "root"
DB_CLAVE = ""
DB_NOMBRE = "voluntariado_db"

NOMBRE_APP = "Manos Unidas"
SUBTITULO_APP = "Sistema de voluntariado y donaciones"

ROL_ADMINISTRADOR = 1
ROL_VOLUNTARIO = 3
ROL_COORDINADOR = 2
ESTADO_VOL_PENDIENTE = "pendiente"


EDAD_MINIMA = 18

MACRODISTRITOS = ["Centro", "Cotahuma", "Max Paredes", "Periférica", "San Antonio", "Sur", "Mallasa", "Hampaturi", "Zongo"]

FALTAS_LIMITE = 5  # faltas para avisar al administrador

import os
CARPETA_DOCUMENTOS = os.path.join(os.path.expanduser("~"), "voluntariado_documentos")
TAMANO_MAX_DOCUMENTO = 3 * 1024 * 1024  # 3 MB por archivo

# Colores
ROJO = "#DA291C"
ROJO_OSCURO = "#A81F15"
ROJO_CLARO = "#FBE3E1"
NEGRO = "#232323"
GRIS = "#6B6B6B"
GRIS_CLARO = "#D5D5D2"
BLANCO = "#FFFFFF"
FONDO = "#FCF0EE"

FUENTE = "Helvetica"

VERSION = "1"
