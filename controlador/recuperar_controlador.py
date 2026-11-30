# Controlador de Olvidaste tu contraseña
# solo comprueba que el correo exista

from mysql.connector import Error as ErrorMySQL

from modelo import usuario_modelo
from utilidades import seguridad, validaciones
from utilidades.respuesta import Respuesta


def _error_conexion(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class RecuperarControlador:
    def verificar_correo(self, correo):
        #Paso 1, si sale bien Respuesta.datos trae id_usuario y usuario
        correo, error = validaciones.validar_correo(correo)
        if error:
            return Respuesta(False, "Correo no válido", error)

        try:
            datos = usuario_modelo.buscar_por_correo(correo)
        except ErrorMySQL as e:
            return _error_conexion(e)

        if datos is None:
            return Respuesta(False, "No encontrado", "No existe una cuenta con ese correo.", tipo="error")
        if datos["activo"] != 1:
            return Respuesta(False, "Cuenta desactivada",
                             "Esa cuenta está desactivada. Comunícate con un administrador.")
        return Respuesta(True, datos=datos)

    def guardar_contrasena(self, id_usuario, nueva, repetida):
        #Paso 2
        _, error = validaciones.validar_contrasena(nueva)
        if error:
            return Respuesta(False, "Contraseña no válida", error)
        _, error = validaciones.validar_repetir_contrasena(nueva, repetida)
        if error:
            return Respuesta(False, "No coinciden", error)

        try:
            usuario_modelo.cambiar_contrasena(id_usuario, seguridad.encriptar(nueva))
        except ErrorMySQL as e:
            return _error_conexion(e)

        return Respuesta(True, "Listo", "Tu contraseña se cambió. Ya puedes iniciar sesión.", tipo="info")
