# Controlador del login
from mysql.connector import Error as ErrorMySQL

import config

from modelo import usuario_modelo
from utilidades import seguridad
from utilidades.respuesta import Respuesta


class LoginControlador:
    def ingresar(self, usuario, clave):
        usuario = usuario.strip()

        if usuario == "" or clave == "":
            return Respuesta(False, "Faltan datos", "Escribe tu usuario y tu contraseña.")

        try:
            datos = usuario_modelo.buscar_usuario(usuario)
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")

        # Comparar la contraseña con el hash bcrypt
        if datos is None:
            return Respuesta(False, "Error", "Usuario o contraseña incorrectos.", tipo="error")
        if not seguridad.coincide(clave, datos["contrasena"]):
            self._bitacora(datos["id_usuario"], "Intento de ingreso fallido",
                           f"Contraseña incorrecta para {datos['usuario']}")
            return Respuesta(False, "Error", "Usuario o contraseña incorrectos.", tipo="error")

        if datos["activo"] != 1:
            self._bitacora(datos["id_usuario"], "Intento de ingreso fallido",
                           f"{datos['usuario']} intentó entrar con la cuenta desactivada")
            return Respuesta(False, "Cuenta desactivada",
                             "Tu cuenta está desactivada. Comunícate con un administrador.")

        try:
            usuario_modelo.actualizar_ultimo_acceso(datos["id_usuario"])
        except ErrorMySQL:
            pass
        self._bitacora(datos["id_usuario"], "Inicio de sesión", f"{datos['usuario']} inició sesión")

        nombre = datos["nombres"] + " " + datos["apellido_paterno"]

        sesion_datos = {
            "id_usuario": datos["id_usuario"],
            "id_rol": datos["id_rol"],
            "id_voluntario": datos["id_voluntario"],
            "id_coordinador": datos["id_usuario"] if datos["id_rol"] == config.ROL_COORDINADOR else None,
            "usuario": datos["usuario"],
            "correo": datos["correo"],
            "nombre": nombre,
        }
        return Respuesta(True, datos=sesion_datos)

    def _bitacora(self, id_usuario, accion, detalle):
        try:
            usuario_modelo.anotar_bitacora(id_usuario, accion, detalle)
        except ErrorMySQL:
            pass
