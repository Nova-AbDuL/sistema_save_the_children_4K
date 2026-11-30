# Controlador de la cuenta del usuario que inició sesión
# Ver los datos de la cuenta y cambiar la contraseña

from mysql.connector import Error as ErrorMySQL

import config
from modelo import usuario_modelo
from utilidades import formatos, seguridad, sesion, validaciones
from utilidades.respuesta import Respuesta


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class CuentaControlador:
    def datos_acerca(self):
        #Texto de la ventana Acerca del sistema
        return [
            ("Sistema", config.NOMBRE_APP + " - " + config.SUBTITULO_APP),
            ("Versión", config.VERSION + " (prototipo académico)"),
            ("Hecho con", "Python, tkinter, ttkbootstrap y MySQL"),
            ("Arquitectura", "MVC: modelo, vista y controlador"),
            ("Lugar", "La Paz, Bolivia · 2026"),
        ]

    def datos_cuenta(self):
        #Filas con los datos de la cuenta actual
        try:
            cuenta = usuario_modelo.obtener_cuenta(sesion.obtener()["id_usuario"])
        except ErrorMySQL as error:
            return _error_bd(error)
        if cuenta is None:
            return Respuesta(False, "No encontrada", "No se encontró tu cuenta.")
        filas = [
            ("Usuario", cuenta["usuario"]),
            ("Correo", cuenta["correo"]),
            ("Rol", cuenta["rol"]),
            ("Cuenta creada el", formatos.fecha_corta(cuenta["fecha_creacion"])),
            ("Último acceso", formatos.fecha_corta(cuenta["ultimo_acceso"]) if cuenta["ultimo_acceso"] else "-"),
        ]
        return Respuesta(True, datos=filas)

    def cambiar_contrasena(self, actual, nueva, repetida):
        #Revisa los tres campos
        #Si hay errores Respuesta.errores dice cuál campo falló
        errores = {}
        usuario = sesion.obtener()

        if actual == "":
            errores["actual"] = "Escribe tu contraseña actual."
        else:
            try:
                cuenta = usuario_modelo.buscar_usuario(usuario["usuario"])
            except ErrorMySQL as error:
                return _error_bd(error)
            if cuenta is None or not seguridad.coincide(actual, cuenta["contrasena"]):
                errores["actual"] = "La contraseña actual no es correcta."

        _, error = validaciones.validar_contrasena(nueva)
        if error:
            errores["nueva"] = str(error)
        elif nueva == actual:
            errores["nueva"] = "La nueva contraseña debe ser distinta a la actual."

        _, error = validaciones.validar_repetir_contrasena(nueva, repetida)
        if error and "nueva" not in errores:
            errores["repetida"] = str(error)

        if errores:
            return Respuesta(False, "Revisa tus datos", "Corrige los campos marcados en rojo.", errores=errores)

        try:
            usuario_modelo.cambiar_contrasena(usuario["id_usuario"], seguridad.encriptar(nueva))
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, "Contraseña cambiada", "Tu contraseña se cambió correctamente.", tipo="info")
