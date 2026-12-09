# Configuración general de la aplicación.
# Aquí están los datos que más vas a cambiar: la base de datos y los colores.

# ---------- Base de datos (cambia estos datos por los tuyos) ----------
DB_HOST = "localhost"
DB_PUERTO = 3306          # el de MySQL Workbench suele ser 3306
DB_USUARIO = "root"
DB_CLAVE = ""
DB_NOMBRE = "voluntariado_db"

# ---------- Textos ----------
NOMBRE_APP = "Manos Unidas"
SUBTITULO_APP = "Sistema de voluntariado y donaciones"

# ---------- Ids de las tablas de catálogo (los mismos de voluntariado_db.sql) ----------
ROL_ADMINISTRADOR = 1
ROL_VOLUNTARIO = 3
ROL_COORDINADOR = 2
ESTADO_VOL_PENDIENTE = "pendiente"

# ---------- Reglas ----------
EDAD_MINIMA = 18

# Horario permitido para crear actividades (solo de día): las horas se eligen de una lista
HORA_ACTIVIDAD_MIN = "06:00"      # la primera hora de inicio
HORA_ACTIVIDAD_MAX = "21:00"      # la última hora de fin
PASO_MINUTOS = 15                 # las horas se ofrecen cada 15 minutos
ANTICIPACION_MINUTOS = 30         # una actividad de hoy debe empezar al menos 30 min después de ahora
# Macrodistritos del municipio de La Paz (el sistema funciona solo en La Paz)
MACRODISTRITOS = ["Centro", "Cotahuma", "Max Paredes", "Periférica", "San Antonio", "Sur", "Mallasa",
                  "Hampaturi", "Zongo"]

FALTAS_LIMITE = 5          # faltas sin justificar para avisar al administrador

# ---------- Documentos de los voluntarios ----------
# Carpeta PRIVADA fuera del proyecto: cada persona tiene su subcarpeta (ci_apellido_nombre).
# Cambia solo esta linea si quieres guardarlos en otro lugar.
import os
CARPETA_DOCUMENTOS = os.path.join(os.path.expanduser("~"), "voluntariado_documentos")
TAMANO_MAX_DOCUMENTO = 3 * 1024 * 1024   # 3 MB por archivo

# ---------- Colores de la ONG ----------
ROJO = "#DA291C"
ROJO_OSCURO = "#A81F15"
ROJO_CLARO = "#FBE3E1"
NEGRO = "#232323"
GRIS = "#6B6B6B"
GRIS_CLARO = "#D5D5D2"
BLANCO = "#FFFFFF"
FONDO = "#FCF0EE"

# ---------- Letra ----------
# "Helvetica" funciona en Windows y en Linux (Tk usa una letra parecida).
FUENTE = "Helvetica"

VERSION = "1.1"
