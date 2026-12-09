# CONTROLADOR de "Nuevo voluntario" (lo crea el ADMINISTRADOR desde su panel).
# Reglas (más flexibles que el registro público):
#   - Solo un administrador.
#   - Los mismos campos y formatos que el registro, pero los documentos son opcionales.
#   - El administrador escribe la contraseña inicial.
#   - Por defecto el voluntario queda aprobado (puede dejarlo pendiente).
#   - Usuario, correo y cédula no pueden repetirse. Todo queda en la bitácora.
# Reutiliza las reglas de RegistroControlador sin modificarlo. No usa tkinter.

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

import config
from controlador.registro_controlador import RegistroControlador
from modelo import usuario_modelo, voluntario_modelo
from utilidades import documentos, seguridad, sesion
from utilidades.respuesta import Respuesta


class AdminVoluntarioNuevoControlador(RegistroControlador):
    def validar_documento(self, tipo, ruta):
        """Aquí ningún documento es obligatorio."""
        return documentos.revisar(ruta, False)

    @staticmethod
    def _es_admin():
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    def crear(self, valores, rutas, aprobado=True):
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede crear voluntarios.")
        admin = sesion.obtener()

        limpios, errores = {}, {}
        for campo in self.CAMPOS:
            limpios[campo], error = self._validar(campo, valores)
            if error:
                errores[campo] = error
        for tipo, _, _ in self.DOCUMENTOS:
            error = documentos.revisar(rutas.get(tipo, ""), False)
            if error:
                errores["doc_" + tipo] = error
        if errores:
            return self._con_errores(errores)

        try:
            if usuario_modelo.existe_usuario(limpios["usuario"]):
                errores["usuario"] = "Ese nombre de usuario ya está en uso. Elige otro."
            if usuario_modelo.existe_correo(limpios["correo"]):
                errores["correo"] = "Ya existe una cuenta con ese correo."
            if usuario_modelo.existe_cedula(limpios["cedula"]):
                errores["cedula"] = "Ya existe una persona registrada con esa cédula."
        except ErrorMySQL as error:
            return self._error_conexion(error)
        if errores:
            return self._con_errores(errores)

        datos = dict(limpios)
        datos["contrasena"] = seguridad.encriptar(limpios["clave"])
        datos["id_rol"] = config.ROL_VOLUNTARIO
        carpeta = documentos.nombre_carpeta(limpios["cedula"], limpios["apellido_paterno"], limpios["nombres"])
        elegidos = {tipo: rutas[tipo] for tipo, _, _ in self.DOCUMENTOS if rutas.get(tipo)}
        try:
            guardados = documentos.guardar(elegidos, carpeta) if elegidos else {}
        except OSError as error:
            documentos.borrar_carpeta(carpeta)
            return Respuesta(False, "Error", "No se pudieron guardar los documentos.\n\nDetalle: " + str(error),
                             tipo="error")

        nombre = f"{limpios['nombres']} {limpios['apellido_paterno']}".strip()
        estado = "aprobado" if aprobado else "pendiente"
        detalle = (f"{admin['usuario']} creó la cuenta del voluntario {nombre} "
                   f"(usuario {limpios['usuario']}), estado {estado}")
        try:
            voluntario_modelo.crear_por_admin(datos, list(guardados.items()), admin["id_usuario"],
                                              aprobado, detalle)
        except IntegrityError as error:
            if elegidos:
                documentos.borrar_carpeta(carpeta)
            return self._con_errores(self._repetido(str(error)))
        except ErrorMySQL as error:
            if elegidos:
                documentos.borrar_carpeta(carpeta)
            return self._error_conexion(error)

        if aprobado:
            texto = (f"Se creó la cuenta de {nombre}, ya aprobada.\n"
                     "Entrégale su usuario y contraseña inicial.")
        else:
            texto = (f"Se creó la cuenta de {nombre}, en estado pendiente.\n"
                     "Podrás aprobarla desde la lista de voluntarios.")
        return Respuesta(True, "Voluntario creado", texto, tipo="info")
