# CONTROLADOR del módulo "Actividades" del administrador:
# listar, ver el detalle, crear, editar, iniciar, finalizar y cancelar actividades,
# y crear lugares nuevos. Aquí están las reglas; no usa tkinter.
#
# Ciclo de vida de una actividad:
#     programada --iniciar--> en_curso --finalizar--> finalizada
#     (para finalizar, todos los presentes deben tener hora de salida)
#     programada --cancelar--> cancelada (sus postulaciones pasan a "cancelada"; no se borra nada)
# Solo se puede EDITAR una actividad programada.

from datetime import date, datetime, timedelta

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


def _minutos(texto):
    horas, minutos = texto.split(":")
    return int(horas) * 60 + int(minutos)


def _horas_del_dia():
    """Todas las horas que se ofrecen (HH:MM), de HORA_ACTIVIDAD_MIN a HORA_ACTIVIDAD_MAX cada PASO_MINUTOS."""
    horas, actual = [], _minutos(config.HORA_ACTIVIDAD_MIN)
    while actual <= _minutos(config.HORA_ACTIVIDAD_MAX):
        horas.append(f"{actual // 60:02d}:{actual % 60:02d}")
        actual += config.PASO_MINUTOS
    return horas


class AdminActividadesControlador:
    # Orden en que se revisan los campos del formulario de actividad
    CAMPOS = ["nombre", "descripcion", "categoria", "lugar", "fecha", "hora_inicio", "hora_fin", "cupo"]
    MACRODISTRITOS = config.MACRODISTRITOS
    CAMPOS_LUGAR = ["lugar_nombre", "lugar_direccion", "lugar_macrodistrito", "lugar_referencia"]

    def filtros(self):
        return FILTROS

    # ---------- Fechas y horas que se pueden elegir ----------
    @staticmethod
    def rango_fecha(hoy=None):
        """(primer día, último día) que se puede elegir: desde hoy hasta 2 años."""
        hoy = hoy or date.today()
        return hoy, hoy + timedelta(days=730)

    def horarios(self, fecha="", hora_inicio="", ahora=None):
        """Las horas que ofrece el formulario: {"inicio": [...], "fin": [...]} (listas de HH:MM).
        - El inicio va de HORA_ACTIVIDAD_MIN hasta 15 minutos antes del fin del horario.
        - Si la actividad es hoy, el inicio debe ser al menos ANTICIPACION_MINUTOS después de ahora.
        - El fin es siempre posterior al inicio elegido."""
        ahora = ahora or datetime.now()
        horas = _horas_del_dia()
        inicio = horas[:-1]
        if self._es_hoy(fecha, ahora):
            limite = ahora + timedelta(minutes=config.ANTICIPACION_MINUTOS)
            inicio = [h for h in inicio if datetime.combine(ahora.date(), datetime.strptime(h, "%H:%M").time())
                      >= limite]
        fin = horas[1:]
        if hora_inicio in horas:
            fin = [h for h in fin if _minutos(h) > _minutos(hora_inicio)]
        return {"inicio": inicio, "fin": fin}

    @staticmethod
    def _es_hoy(fecha, ahora):
        try:
            return datetime.strptime(fecha.strip(), "%d/%m/%Y").date() == ahora.date()
        except ValueError:
            return False

    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")

    # ---------- Lista ----------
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

    # ---------- Detalle ----------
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

    # ---------- Opciones de las listas del formulario ----------
    def opciones_formulario(self):
        """Devuelve los nombres de categorías y lugares para las listas desplegables."""
        if not self._es_admin():
            return self._sin_permiso()
        try:
            categorias = [c["nombre"] for c in modelo.listar_categorias()]
            lugares = [l["nombre"] for l in modelo.listar_lugares()]
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos={"categorias": categorias, "lugares": lugares})

    # ---------- Validación de campos ----------
    def _validar(self, campo, v, hoy=None, ahora=None):
        """Revisa UN campo. v es el diccionario con todo lo escrito. Devuelve (valor, error)."""
        ahora = ahora or (datetime.combine(hoy, datetime.now().time()) if hoy else datetime.now())
        hoy = ahora.date()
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
            if v["hora_inicio"].strip() == "":
                return "", "Elige la hora de inicio."
            inicio, error = val.validar_hora(v["hora_inicio"], "la hora de inicio")
            if error:
                return inicio, error
            if inicio not in _horas_del_dia()[:-1]:
                return inicio, (f"Elige una hora de la lista: de {config.HORA_ACTIVIDAD_MIN} a "
                                f"{_horas_del_dia()[-2]}, cada {config.PASO_MINUTOS} minutos.")
            if inicio not in self.horarios(v["fecha"], ahora=ahora)["inicio"]:
                return inicio, (f"Como la actividad es hoy, debe empezar al menos {config.ANTICIPACION_MINUTOS} "
                                "minutos después de la hora actual.")
            return inicio, ""
        if campo == "hora_fin":
            if v["hora_fin"].strip() == "":
                return "", "Elige la hora de fin."
            fin, error = val.validar_hora(v["hora_fin"], "la hora de fin")
            if error:
                return fin, error
            if fin not in _horas_del_dia()[1:]:
                return fin, (f"Elige una hora de la lista: hasta las {config.HORA_ACTIVIDAD_MAX}, "
                             f"cada {config.PASO_MINUTOS} minutos.")
            inicio, error_inicio = val.validar_hora(v["hora_inicio"])
            if error_inicio == "" and fin <= inicio:
                return fin, "La hora de fin debe ser después de la hora de inicio."
            return fin, ""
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
        """Nombres válidos de las listas. Si no se puede consultar, devuelve lista vacía."""
        try:
            if cual == "categorias":
                return [c["nombre"] for c in modelo.listar_categorias()]
            return [l["nombre"] for l in modelo.listar_lugares()]
        except ErrorMySQL:
            return []

    def validar_campo(self, campo, valores, escribiendo=False):
        """Para validar en pantalla. Devuelve el mensaje o "" si está bien."""
        error = self._validar(campo, valores)[1]
        if escribiendo and isinstance(error, val.Incompleto):
            return ""
        return error

    # ---------- Crear / editar ----------
    def guardar(self, valores, id_actividad=None, ruta_foto="", hoy=None, ahora=None):
        """Crea la actividad (id_actividad=None) o guarda los cambios de una existente.
        ruta_foto: archivo elegido para la foto ("" = no cambiar / sin foto)."""
        if not self._es_admin():
            return self._sin_permiso()
        limpios, errores = {}, {}
        for campo in self.CAMPOS:
            limpios[campo], error = self._validar(campo, valores, hoy, ahora)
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

    # ---------- Cambios de estado ----------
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
        """Finaliza la actividad. Las horas de cada voluntario salen de su hora de entrada y salida."""
        if not self._es_admin():
            return self._sin_permiso()
        return self._estado(id_actividad, "en_curso", "finalizada", "Finalizar actividad", "finalizó")

    # ---------- Coordinadores de la actividad ----------
    def coordinadores_disponibles(self, id_actividad):
        """Coordinadores activos que todavía no están en la actividad: [(id, nombre)]."""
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

    # ---------- Lugares ----------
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
