# Colores, fuentes y etiquetas que se usan en todas las pantallas
# Para cambiar el aspecto de la app se cambia aquí

import tkinter.font as tkfont

import config

AMARILLO = "#FFF4D6"
AMARILLO_BORDE = "#F2C94C"
AMARILLO_TEXTO = "#7A5B00"
VERDE = "#2E9E5B"
VERDE_CLARO = "#DFF3E6"
AZUL = "#2F7FB8"
AZUL_CLARO = "#DCEBF6"
GRIS_FONDO = "#EEEEEC"

_fuente = None


def fuente():
    """Devuelve Poppins si está instalada, si no usa la letra de config
    Se llama después de crear la ventana"""
    global _fuente
    if _fuente is None:
        _fuente = "Poppins" if "Poppins" in tkfont.families() else config.FUENTE
    return _fuente


def f(tamano, estilo="normal"):
    """Atajo para escribir fuentes: f(12, "bold")"""
    return (fuente(), tamano, estilo)


# estado: (color de fondo, color de letra, texto)
ESTADOS = {
    "pendiente": (AMARILLO, AMARILLO_TEXTO, "Pendiente"),
    "aceptada": (VERDE_CLARO, "#1F7A44", "Aceptada"),
    "rechazada": (config.ROJO_CLARO, config.ROJO_OSCURO, "Rechazada"),
    "cancelada": (config.GRIS_CLARO, config.GRIS, "Cancelada"),
    "aprobado": (VERDE_CLARO, "#1F7A44", "Aprobado"),
    "rechazado": (config.ROJO_CLARO, config.ROJO_OSCURO, "Rechazado"),
    "inactivo": (GRIS_FONDO, config.GRIS, "Inactivo"),
    "programada": (AZUL_CLARO, "#1F5F8A", "Programada"),
    "en_curso": (AMARILLO, AMARILLO_TEXTO, "En curso"),
    "finalizada": (GRIS_FONDO, config.GRIS, "Finalizada"),
    "cancelada": (config.ROJO_CLARO, config.ROJO_OSCURO, "Cancelada"),
    "confirmada": (VERDE_CLARO, "#1F7A44", "Confirmada"),
    "presente": (VERDE_CLARO, "#1F7A44", "Presente"),
    "ausente": (config.ROJO_CLARO, config.ROJO_OSCURO, "Ausente"),
    "justificada": (AZUL_CLARO, "#1F5F8A", "Justificada"),
    "activa": (VERDE_CLARO, "#1F7A44", "Activa"),
    "inactiva": (GRIS_FONDO, config.GRIS, "Inactiva"),
    "solicitado": (AMARILLO, AMARILLO_TEXTO, "Solicitado"),
    "asignado": (AZUL_CLARO, "#1F5F8A", "Asignado"),
    "recogido": (VERDE_CLARO, "#1F7A44", "Recogido"),
}
