# Controlador del módulo Coordinadores del administrador
# Crear las cuentas de coordinador, verlas y desactivarlas o reactivarlas

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

import config
from controlador import documentos_admin
from modelo import coordinador_modelo as modelo
from modelo import usuario_modelo
from utilidades import documentos, formatos, seguridad, sesion, validaciones as val
from utilidades.respuesta import Respuesta

FILTROS = [(1, "Activos"), (0, "Inactivos"), (None, "Todos")]

CAMPOS = ["nombres", "apellido_paterno", "apellido_materno", "cedula", "extension", "telefono", "correo",
          "usuario", "clave", "clave2"]
EXTENSIONES = ["LP", "CB", "SC", "OR", "PT", "CH", "TJ", "BE", "PD"]


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class AdminCoordinadoresControlador:
    CAMPOS = CAMPOS
    EXTENSIONES = EXTENSIONES
    DOCUMENTOS = documentos.TIPOS  # (clave, texto, obligatorio) la ventana los dibuja con esta lista

    def filtros(self):
        return FILTROS

    @staticmethod
    def _es_admin():
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")

    # lista
    def datos_lista(self, activo=1, texto=""):
        if not self._es_admin():
            return self._sin_permiso()
        texto = " ".join(texto.split())
        try:
            conteos = modelo.contar_por_activo()
            filas = modelo.listar(activo, texto)
        except ErrorMySQL as error:
            return _error_bd(error)
        datos = {
            "conteos": {1: conteos.get(1, 0), 0: conteos.get(0, 0),
                        "todos": conteos.get(1, 0) + conteos.get(0, 0)},
            "filas": [{
                "id_coordinador": f["id_coordinador"],
                "nombre": f["nombre"].strip(),
                "usuario": f["usuario"],
                "telefono": f["telefono"],
                "actividades": int(f["actividades"]),
                "recojos": int(f["recojos"]),
                "estado": "activa" if f["activo"] else "inactiva",
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    # detalle
    def datos_detalle(self, id_coordinador):
        if not self._es_admin():
            return self._sin_permiso()
        try:
            c = modelo.obtener(id_coordinador)
        except ErrorMySQL as error:
            return _error_bd(error)
        if c is None:
            return Respuesta(False, "No encontrado", "Ese coordinador ya no existe.")
        activo = bool(c["activo"])
        datos = {
            "id_coordinador": id_coordinador,
            "nombre": c["nombre"].strip(),
            "estado": "activa" if activo else "inactiva",
            "documentos": documentos_admin.lista(id_coordinador),
            "filas": [("Cédula", f"{c['cedula']} {c['extension_cedula']}"), ("Usuario", c["usuario"]),
                      ("Correo", c["correo"]), ("Teléfono", c["telefono"]),
                      ("Cuenta", "Activa" if activo else "Inactiva"),
                      ("Actividades asignadas", str(c["actividades"])),
                      ("Recojos pendientes", str(c["recojos"]))],
            "acciones": [("desactivar", "Desactivar cuenta", "borde")] if activo
            else [("reactivar", "Reactivar cuenta", "rojo")],
        }
        return Respuesta(True, datos=datos)

    # crear
    def _validar(self, campo, v):
        if campo == "nombres":
            return val.validar_nombres(v["nombres"])
        if campo == "apellido_paterno":
            return val.validar_apellido_paterno(v["apellido_paterno"])
        if campo == "apellido_materno":
            return val.validar_apellido_materno_opcional(v["apellido_materno"])
        if campo == "cedula":
            return val.validar_cedula(v["cedula"])
        if campo == "extension":
            return val.validar_opcion(v["extension"], self.EXTENSIONES, "la extensión de la cédula")
        if campo == "telefono":
            return val.validar_telefono(v["telefono"], "el teléfono")
        if campo == "correo":
            return val.validar_correo(v["correo"])
        if campo == "usuario":
            return val.validar_usuario(v["usuario"])
        if campo == "clave":
            return val.validar_contrasena(v["clave"])
        if campo == "clave2":
            return val.validar_repetir_contrasena(v["clave"], v["clave2"])
        return "", ""

    def validar_campo(self, campo, valores, escribiendo=False):
        error = self._validar(campo, valores)[1]
        if escribiendo and isinstance(error, val.Incompleto):
            return ""
        return error

    def validar_documento(self, tipo, ruta):
        #Revisa el archivo elegido para un documento, devuelve el error o vacío
        obligatorio = any(t == tipo and obl for t, _, obl in self.DOCUMENTOS)
        return documentos.revisar(ruta, obligatorio)

    def crear(self, valores, rutas=None):
        #valores son los campos escritos y rutas son los archivos elegidos
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        rutas = rutas or {}
        limpios, errores = {}, {}
        for campo in CAMPOS:
            limpios[campo], error = self._validar(campo, valores)
            if error:
                errores[campo] = error
        for tipo, _, obligatorio in self.DOCUMENTOS:
            error = documentos.revisar(rutas.get(tipo, ""), obligatorio)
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
            return _error_bd(error)
        if errores:
            return self._con_errores(errores)

        datos = dict(limpios)
        datos["contrasena"] = seguridad.encriptar(limpios["clave"])
        datos["id_rol"] = config.ROL_COORDINADOR
        nombre = f"{limpios['nombres']} {limpios['apellido_paterno']}"
        detalle = f"{admin['usuario']} creó la cuenta de coordinador {nombre} (usuario {limpios['usuario']})"
        carpeta = documentos.nombre_carpeta(limpios["cedula"], limpios["apellido_paterno"], limpios["nombres"])
        elegidos = {tipo: rutas[tipo] for tipo, _, _ in self.DOCUMENTOS if rutas.get(tipo)}
        try:
            guardados = documentos.guardar(elegidos, carpeta)
        except OSError as error:
            documentos.borrar_carpeta(carpeta)  # carpeta nueva de esta cuenta, se limpia si falló
            return Respuesta(False, "Error", "No se pudieron guardar los documentos.\n\nDetalle: " + str(error),
                             tipo="error")
        try:
            modelo.crear(datos, list(guardados.items()), admin["id_usuario"], detalle)
        except IntegrityError:
            documentos.borrar_carpeta(carpeta)
            return self._con_errores({"usuario": "Ese usuario, correo o cédula ya existe. Revisa los datos."})
        except ErrorMySQL as error:
            documentos.borrar_carpeta(carpeta)
            return _error_bd(error)
        return Respuesta(True, "Coordinador creado",
                         f"La cuenta de {nombre} quedó creada.\nEntrégale su usuario y su contraseña inicial; "
                         "puede cambiarla desde su panel.", tipo="info")

    # documentos
    def abrir_documento(self, id_usuario, tipo):
        return documentos_admin.abrir(id_usuario, tipo)

    def verificar_documento(self, id_usuario, tipo):
        return documentos_admin.verificar(id_usuario, tipo)

    # desactivar y reactivar
    def mensaje_confirmar(self, id_coordinador, nueva):
        #Texto para confirmar, nueva es desactivar o reactivar
        r = self.datos_detalle(id_coordinador)
        if not r.ok:
            return r
        if nueva == "reactivar":
            return Respuesta(True, datos=f"¿Reactivar la cuenta de {r.datos['nombre']}?")
        c = modelo.obtener(id_coordinador)
        texto = f"¿Desactivar la cuenta de {r.datos['nombre']}? Ya no podrá iniciar sesión."
        if c["actividades"] or c["recojos"]:
            texto += (f"\n\nTiene {c['actividades']} actividades asignadas y {c['recojos']} recojos pendientes."
                      "\nAsígnalos a otro coordinador.")
        return Respuesta(True, datos=texto)

    def cambiar_cuenta(self, id_coordinador, nueva):
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        activo_nuevo = 0 if nueva == "desactivar" else 1
        try:
            c = modelo.obtener(id_coordinador)
            if c is None:
                return Respuesta(False, "No encontrado", "Ese coordinador ya no existe.")
            nombre = c["nombre"].strip()
            verbo = "desactivó" if activo_nuevo == 0 else "reactivó"
            accion = "Desactivar coordinador" if activo_nuevo == 0 else "Reactivar coordinador"
            detalle = f"{admin['usuario']} {verbo} la cuenta del coordinador {nombre}"
            hecho = modelo.cambiar_activo(id_coordinador, 1 - activo_nuevo, activo_nuevo,
                                          admin["id_usuario"], accion, detalle)
        except ErrorMySQL as error:
            return _error_bd(error)
        if not hecho:
            return Respuesta(False, "Ya fue modificado", "Otro administrador cambió esta cuenta hace un momento.")
        estado = "inactiva" if activo_nuevo == 0 else "activa"
        return Respuesta(True, "Listo", f"La cuenta de {nombre} ahora está {estado}.", tipo="info")

    @staticmethod
    def _con_errores(errores):
        cantidad = len(errores)
        texto = ("Hay 1 campo con un problema. Revisa el que está marcado en rojo." if cantidad == 1 else
                 f"Hay {cantidad} campos con problemas. Revisa los que están marcados en rojo.")
        return Respuesta(False, "Revisa los datos", texto, errores=errores)
