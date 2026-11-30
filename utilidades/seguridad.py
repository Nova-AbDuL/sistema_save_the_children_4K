# Contraseñas con bcrypt
# bcrypt le agrega una sal al azar a cada contraseña
# El hash mide 60 caracteres

import bcrypt


def encriptar(clave):
    """Convierte la contraseña en un hash bcrypt"""
    return bcrypt.hashpw(clave.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def coincide(clave, hash_guardado):
    """Devuelve True si la contraseña coincide con el hash guardado"""
    try:
        return bcrypt.checkpw(clave.encode("utf-8"), hash_guardado.encode("utf-8"))
    except ValueError:
        # hash mal formado
        return False
