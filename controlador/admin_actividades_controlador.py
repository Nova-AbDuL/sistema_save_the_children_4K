# Controlador del módulo Actividades del administrador
# Solo se puede editar una actividad programada

from datetime import datetime

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

import config
from modelo import admin_actividad_modelo as modelo
from modelo import asistencia_modelo
from modelo import coordinador_modelo
from utilidades import archivos, formatos, sesion, validaciones as val
from utilidades.respuesta import Respuesta

FILTROS = [
    ("programada", "Programadas"),
    ("en_curso", "En curso"),
    ("finalizada", "Finalizadas"),
    ("cancelada", "Canceladas"),
    (None, "Todas"),
]


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


def _con_errores(errores):
    cantidad = len(errores)
    if cantidad == 1:
        texto = "Hay 1 campo con un problema. Revisa el que está marcado en rojo."
    else:
        texto = f"Hay {cantidad} campos con problemas. Revisa los que están marcados en rojo."
    return Respuesta(False, "Revisa los datos", texto, errores=errores)


def _a_texto_hora(valor):
    return formatos.hora(valor)


class AdminActividadesControlador:
    # Orden en que se revisan los campos del formulario
    CAMPOS = ["nombre", "descripcion", "categoria", "lugar", "fecha", "hora_inicio", "hora_fin", "cupo"]
    MACRODISTRITOS = config.MACRODISTRITOS
    CAMPOS_LUGAR = ["lugar_nombre", "lugar_direccion", "lugar_macrodistrito", "lugar_referencia"]

    def filtros(self):
        return FILTROS

    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")

    # lista
    def datos_lista(self, estado=None, texto=""):
        if not self._es_admin():
            return self._sin_permiso()
        texto = " ".join(texto.split())
        try:
            conteos = modelo.contar_por_estado()
            filas = modelo.listar(estado, texto)
        except ErrorMySQL as error:
            return _error_bd(error)
        conteos["todos"] = sum(conteos.values())
        datos = {
            "conteos": conteos,
            "filas": [{
                "id_actividad": f["id_actividad"],
                "nombre": f["nombre"],
                "categoria": f["categoria"],
                "fecha": formatos.fecha_corta(f["fecha"]),
                "horario": formatos.rango_horas(f["hora_inicio"], f["hora_fin"]),
                "lugar": f["lugar"],
                "cupos": f"{f['aceptadas']} / {f['cupo']}",
                "estado": f["estado"],
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    # detalle
    def datos_detalle(self, id_actividad):
        if not self._es_admin():
            return self._sin_permiso()
        try:
            a = modelo.obtener(id_actividad)
            coordinadores = coordinador_modelo.listar_de_actividad(id_actividad) if a else []
        except ErrorMySQL as error:
            return _error_bd(error)
        if a is None:
            return Respuesta(False, "No encontrada", "Esa actividad ya no existe.")

        acciones = {
            "programada": [("editar", "Editar", "rojo"), ("iniciar", "Iniciar", "borde"),
                           ("cancelar", "Cancelar", "borde")],
            "en_curso": [("finalizar", "Finalizar", "rojo")],
        }.get(a["estado"], [])

        datos = {
            "id_actividad": a["id_actividad"],
            "nombre": a["nombre"],
            "descripcion": a["descripcion"],
            "estado": a["estado"],
            "categoria": a["categoria"],
            "color": a["color"],
            "imagen": a["imagen"],
            "fecha_texto": formatos.fecha_con_dia(a["fecha"]),
            "horario": formatos.rango_horas(a["hora_inicio"], a["hora_fin"]),
            "lugar": f"{a['lugar']} - {a['direccion']}, {a['macrodistrito']}",
            "cupos_texto": f"{a['aceptadas']} de {a['cupo']} cupos ocupados",
            "postulaciones": [("Pendientes", a["pendientes"]), ("Aceptadas", a["aceptadas"]),
                              ("Rechazadas", a["rechazadas"])],
            "acciones": acciones,
            "coordinadores": [(c["id_coordinador"], c["nombre"].strip()) for c in coordinadores],
            "coordinadores_editables": a["estado"] in ("programada", "en_curso"),
            "pendientes": a["pendientes"],
            "aceptadas": a["aceptadas"],
            # Valores para llenar el formulario al editar
            "formulario": {
                "nombre": a["nombre"], "descripcion": a["descripcion"], "categoria": a["categoria"],
                "lugar": a["lugar"], "fecha": a["fecha"].strftime("%d/%m/%Y"),
                "hora_inicio": _a_texto_hora(a["hora_inicio"]), "hora_fin": _a_texto_hora(a["hora_fin"]),
                "cupo": str(a["cupo"]), "imagen": a["imagen"] or "",
            },
        }
        return Respuesta(True, datos=datos)

    # opciones de las listas del formulario
    def opciones_formulario(self):
        #Devuelve los nombres de categorías y lugares para las listas
        if not self._es_admin():
            return self._sin_permiso()
        try:
            categorias = [c["nombre"] for c in modelo.listar_categorias()]
            lugares = [l["nombre"] for l in modelo.listar_lugares()]
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos={"categorias": categorias, "lugares": lugares})

    # validación de campos
    def _validar(self, campo, v, hoy=None):
        #Revisa un campo, v es el diccionario con todo lo escrito
        #Devuelve (valor, error)
        if campo == "nombre":
            return val.validar_nombre_actividad(v["nombre"])
        if campo == "descripcion":
            return val.validar_descripcion(v["descripcion"])
        if campo == "categoria":
            return val.validar_opcion(v["categoria"], self._nombres("categorias"), "una categoría")
        if campo == "lugar":
            return val.validar_opcion(v["lugar"], self._nombres("lugares"), "un lugar")
        if campo == "fecha":
            return val.validar_fecha_actividad(v["fecha"], hoy)
        if campo == "hora_inicio":
            return val.validar_hora(v["hora_inicio"], "la hora de inicio")
        if campo == "hora_fin":
            fin, error = val.validar_hora(v["hora_fin"], "la hora de fin")
            if error == "":
                inicio, error_inicio = val.validar_hora(v["hora_inicio"])
                if error_inicio == "" and fin <= inicio:
                    return fin, "La hora de fin debe ser después de la hora de inicio."
            return fin, error
        if campo == "cupo":
            return val.validar_cupo(v["cupo"])
        if campo == "lugar_nombre":
            return val.validar_nombre_lugar(v["lugar_nombre"])
        if campo == "lugar_direccion":
            return val.validar_direccion(v["lugar_direccion"], "la dirección del lugar")
        if campo == "lugar_macrodistrito":
            return val.validar_opcion(v.get("lugar_macrodistrito", ""), config.MACRODISTRITOS, "el macrodistrito")
        if campo == "lugar_referencia":
            return val.validar_referencia(v["lugar_referencia"])
        return "", ""

    def _nombres(self, cual):
        #Nombres válidos de las listas, si no se puede consultar devuelve lista vacía
        try:
            if cual == "categorias":
                return [c["nombre"] for c in modelo.listar_categorias()]
            return [l["nombre"] for l in modelo.listar_lugares()]
        except ErrorMySQL:
            return []

    def validar_campo(self, campo, valores, escribiendo=False):
        #Para validar en pantalla, devuelve el mensaje o vacío si está bien
        error = self._validar(campo, valores)[1]
        if escribiendo and isinstance(error, val.Incompleto):
            return ""
        return error

    # crear y editar
    def guardar(self, valores, id_actividad=None, ruta_foto="", hoy=None):
        #Crea la actividad (id_actividad=None) o guarda los cambios de una existente
        #ruta_foto es la foto elegida, vacío es no cambiar o sin foto
        if not self._es_admin():
            return self._sin_permiso()
        limpios, errores = {}, {}
        for campo in self.CAMPOS:
            limpios[campo], error = self._validar(campo, valores, hoy)
            if error:
                errores[campo] = str(error)
        error_foto = archivos.revisar_foto(ruta_foto)
        if error_foto:
            errores["foto"] = error_foto
        if errores:
            return _con_errores(errores)

        admin = sesion.obtener()
        try:
            if id_actividad is not None:
                actual = modelo.obtener(id_actividad)
                if actual is None:
                    return Respuesta(False, "No encontrada", "Esa actividad ya no existe.")
                if actual["estado"] != "programada":
                    return Respuesta(False, "No se puede editar", "Solo se pueden editar actividades programadas.")
                if limpios["cupo"] < actual["aceptadas"]:
                    return _con_errores({"cupo": f"Ya hay {actual['aceptadas']} voluntarios aceptados. "
                                                 f"El cupo no puede ser menor."})
            if modelo.existe_actividad(limpios["nombre"], limpios["fecha"], id_actividad or 0):
                return _con_errores({"nombre": "Ya existe una actividad con ese nombre en esa fecha."})

            categorias = {c["nombre"]: c["id_categoria"] for c in modelo.listar_categorias()}
            lugares = {l["nombre"]: l["id_lugar"] for l in modelo.listar_lugares()}
            imagen = archivos.guardar_foto(ruta_foto, limpios["nombre"]) if ruta_foto else None
            datos = {
                "id_categoria": categorias[limpios["categoria"]], "id_lugar": lugares[limpios["lugar"]],
                "nombre": limpios["nombre"], "descripcion": limpios["descripcion"], "fecha": limpios["fecha"],
                "hora_inicio": limpios["hora_inicio"], "hora_fin": limpios["hora_fin"],
                "cupo": limpios["cupo"], "imagen": imagen,
            }
            fecha = formatos.fecha_corta(datetime.strptime(limpios["fecha"], "%Y-%m-%d").date())
            if id_actividad is None:
                detalle = f"{admin['usuario']} creó la actividad {limpios['nombre']} ({fecha})"
                nuevo_id = modelo.crear(datos, admin["id_usuario"], detalle[:255])
                return Respuesta(True, "Actividad creada", f"La actividad \"{limpios['nombre']}\" quedó programada.",
                                 tipo="info", datos=nuevo_id)
            detalle = f"{admin['usuario']} editó la actividad {limpios['nombre']} ({fecha})"
            if not modelo.actualizar(id_actividad, datos, admin["id_usuario"], detalle[:255]):
                return Respuesta(False, "Ya fue modificada", "Esta actividad cambió de estado hace un momento "
                                                              "y ya no se puede editar.")
            return Respuesta(True, "Cambios guardados", "La actividad se actualizó.", tipo="info",
                             datos=id_actividad)
        except ErrorMySQL as error:
            return _error_bd(error)
        except OSError as error:
            return Respuesta(False, "Error", "No se pudo copiar la foto.\n\nDetalle: " + str(error), tipo="error")

    # cambios de estado
    def _estado(self, id_actividad, desde, hacia, accion, verbo):
        admin = sesion.obtener()
        try:
            a = modelo.obtener(id_actividad)
            if a is None:
                return Respuesta(False, "No encontrada", "Esa actividad ya no existe.")
            if a["estado"] != desde:
                return Respuesta(False, "No se puede",
                                 f"Esta actividad está \"{a['estado']}\"; eso solo se puede hacer con "
                                 f"actividades \"{desde}\".")
            detalle = f"{admin['usuario']} {verbo} la actividad {a['nombre']}"
            if hacia == "finalizada":
                sin_marcar = asistencia_modelo.contar_sin_marcar(id_actividad)
                if sin_marcar:
                    return Respuesta(False, "Falta marcar la asistencia",
                                     f"Hay {sin_marcar} voluntario(s) aceptados sin asistencia marcada. "
                                     "Márcalos en Asistencia (presente, ausente o justificada) antes de finalizar.")
                sin_salida = modelo.contar_sin_salida(id_actividad)
                if sin_salida:
                    return Respuesta(False, "Faltan horas de salida",
                                     f"Hay {sin_salida} voluntario(s) presentes sin hora de salida. "
                                     "Completa su salida en Asistencia antes de finalizar.")
            if hacia == "cancelada":
                hecho = modelo.cancelar(id_actividad, admin["id_usuario"], detalle[:255])
            else:
                hecho = modelo.cambiar_estado(id_actividad, desde, hacia, admin["id_usuario"], accion,
                                              detalle[:255])
        except IntegrityError:
            return Respuesta(False, "No se puede cancelar",
                             "Esta actividad ya tiene asistencias registradas, por eso no se puede cancelar.")
        except ErrorMySQL as error:
            return _error_bd(error)
        if not hecho:
            return Respuesta(False, "Ya fue modificada", "Otro administrador cambió esta actividad hace un momento. "
                                                          "Se actualizará la lista.")
        return Respuesta(True, "Listo", f"La actividad \"{a['nombre']}\" ahora está \"{hacia}\".", tipo="info")

    def iniciar(self, id_actividad):
        if not self._es_admin():
            return self._sin_permiso()
        return self._estado(id_actividad, "programada", "en_curso", "Iniciar actividad", "inició")

    def cancelar(self, id_actividad):
        if not self._es_admin():
            return self._sin_permiso()
        return self._estado(id_actividad, "programada", "cancelada", "Cancelar actividad", "canceló")

    def finalizar(self, id_actividad):
        #Finaliza la actividad, las horas salen de la hora de entrada y salida
        if not self._es_admin():
            return self._sin_permiso()
        return self._estado(id_actividad, "en_curso", "finalizada", "Finalizar actividad", "finalizó")

    # coordinadores de la actividad
    def coordinadores_disponibles(self, id_actividad):
        #Coordinadores activos que todavía no están en la actividad
        if not self._es_admin():
            return self._sin_permiso()
        try:
            ya = {c["id_coordinador"] for c in coordinador_modelo.listar_de_actividad(id_actividad)}
            libres = [(c["id_coordinador"], c["nombre"].strip()) for c in coordinador_modelo.listar_activos()
                      if c["id_coordinador"] not in ya]
        except ErrorMySQL as error:
            return _error_bd(error)
        if not libres:
            return Respuesta(False, "Sin coordinadores", "No hay coordinadores activos para agregar. "
                             "Crea uno en el módulo Coordinadores.")
        return Respuesta(True, datos=libres)

    def agregar_coordinador(self, id_actividad, id_coordinador):
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        try:
            a = modelo.obtener(id_actividad)
            c = coordinador_modelo.obtener(id_coordinador)
            if a is None or c is None:
                return Respuesta(False, "No encontrado", "La actividad o el coordinador ya no existen.")
            detalle = f"{admin['usuario']} asignó a {c['nombre'].strip()} como coordinador de {a['nombre']}"
            resultado = coordinador_modelo.asignar_a_actividad(id_actividad, id_coordinador,
                                                               admin["id_usuario"], detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "actividad":
            return Respuesta(False, "No se puede", "Solo se asignan coordinadores a actividades programadas o en curso.")
        if resultado == "coordinador":
            return Respuesta(False, "No se puede", "La cuenta de ese coordinador está inactiva.")
        if resultado == "ya":
            return Respuesta(False, "Ya asignado", "Ese coordinador ya está en la actividad.")
        return Respuesta(True, "Listo", f"{c['nombre'].strip()} ahora coordina \"{a['nombre']}\".", tipo="info")

    def quitar_coordinador(self, id_actividad, id_coordinador):
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        try:
            a = modelo.obtener(id_actividad)
            c = coordinador_modelo.obtener(id_coordinador)
            if a is None or c is None:
                return Respuesta(False, "No encontrado", "La actividad o el coordinador ya no existen.")
            if a["estado"] not in ("programada", "en_curso"):
                return Respuesta(False, "No se puede", "Esa actividad ya no se puede cambiar.")
            detalle = f"{admin['usuario']} quitó a {c['nombre'].strip()} de la coordinación de {a['nombre']}"
            resultado = coordinador_modelo.quitar_de_actividad(id_actividad, id_coordinador,
                                                               admin["id_usuario"], detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "ya":
            return Respuesta(False, "Ya fue quitado", "Ese coordinador ya no estaba en la actividad.")
        return Respuesta(True, "Listo", f"{c['nombre'].strip()} ya no coordina \"{a['nombre']}\".", tipo="info")

    # lugares
    def crear_lugar(self, valores):
        if not self._es_admin():
            return self._sin_permiso()
        limpios, errores = {}, {}
        for campo in self.CAMPOS_LUGAR:
            limpios[campo], error = self._validar(campo, valores)
            if error:
                errores[campo] = str(error)
        if errores:
            return _con_errores(errores)
        admin = sesion.obtener()
        try:
            detalle = f"{admin['usuario']} creó el lugar {limpios['lugar_nombre']}"
            modelo.crear_lugar(limpios["lugar_nombre"], limpios["lugar_direccion"], limpios["lugar_macrodistrito"],
                               limpios["lugar_referencia"] or None, admin["id_usuario"], detalle[:255])
        except IntegrityError:
            return _con_errores({"lugar_nombre": "Ya existe un lugar con ese nombre."})
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, "Lugar creado", f"El lugar \"{limpios['lugar_nombre']}\" ya está disponible.",
                         tipo="info", datos=limpios["lugar_nombre"])
