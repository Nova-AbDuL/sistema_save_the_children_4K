# Guarda el usuario que inició sesión mientras la app está abierta
_usuario_actual = None


def iniciar(datos):
    global _usuario_actual
    _usuario_actual = datos


def obtener():
    return _usuario_actual


def cerrar():
    global _usuario_actual
    _usuario_actual = None
