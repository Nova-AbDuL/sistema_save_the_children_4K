# Guarda el usuario que inició sesión mientras la app está abierta
# Los demás módulos usan sesion.obtener() para saber quién es

_usuario_actual = None


def iniciar(datos):
    """Guarda los datos del usuario sin la contraseña"""
    global _usuario_actual
    _usuario_actual = datos


def obtener():
    """Devuelve el usuario actual o None si no hay sesión"""
    return _usuario_actual


def cerrar():
    """Borra la sesión"""
    global _usuario_actual
    _usuario_actual = None
