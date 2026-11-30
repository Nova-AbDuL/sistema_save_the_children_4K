# Controlador del login, decide qué pasa cuando alguien intenta ingresar

from mysql.connector import Error as ErrorMySQL

import config

from modelo import usuario_modelo
from utilidades import seguridad
from utilidades.respuesta import Respuesta


class LoginControlador:
    def ingresar(self, usuario, clave):
        usuario = usuario.strip()

        # 1. Que no estén vacíos
        if usuario == "" or clave == "":
            return Respuesta(False, "Faltan datos", "Escribe tu usuario y tu contraseña.")

        # 2. Buscar el usuario en la base de datos
        try:
            datos = usuario_modelo.buscar_usuario(usuario)
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")

        # 3. Comparar la contraseña con el hash bcrypt
        # El mensaje es el mismo si falla el usuario o la contraseña
        # para que nadie sepa qué usuarios existen
        if datos is None:
            return Respuesta(False, "Error", "Usuario o contraseña incorrectos.", tipo="error")
        if not seguridad.coincide(clave, datos["contrasena"]):
            self._bitacora(datos["id_usuario"], "Intento de ingreso fallido",
                           f"Contraseña incorrecta para {datos['usuario']}")
            return Respuesta(False, "Error", "Usuario o contraseña incorrectos.", tipo="error")

        # 4. La cuenta debe estar activa
        if datos["activo"] != 1:
            self._bitacora(datos["id_usuario"], "Intento de ingreso fallido",
                           f"{datos['usuario']} intentó entrar con la cuenta desactivada")
            return Respuesta(False, "Cuenta desactivada",
                             "Tu cuenta está desactivada. Comunícate con un administrador.")

        # 5. Guardar la fecha del último ingreso y anotarlo en la bitácora, si falla no es grave
        try:
            usuario_modelo.actualizar_ultimo_acceso(datos["id_usuario"])
        except ErrorMySQL:
            pass
        self._bitacora(datos["id_usuario"], "Inicio de sesión", f"{datos['usuario']} inició sesión")

        # 6. Armar los datos de la sesión sin la contraseña
        nombre = datos["nombres"] + " " + datos["apellido_paterno"]  # todos los roles tienen nombre

        sesion_datos = {
            "id_usuario": datos["id_usuario"],
            "id_rol": datos["id_rol"],
            "id_voluntario": datos["id_voluntario"],  # None si no es voluntario
            "id_coordinador": datos["id_usuario"] if datos["id_rol"] == config.ROL_COORDINADOR else None,
            "usuario": datos["usuario"],
            "correo": datos["correo"],
            "nombre": nombre,
        }
        return Respuesta(True, datos=sesion_datos)

    def _bitacora(self, id_usuario, accion, detalle):
        #Anota en la bitácora, si falla no se detiene el login
        try:
            usuario_modelo.anotar_bitacora(id_usuario, accion, detalle)
        except ErrorMySQL:
            pass
