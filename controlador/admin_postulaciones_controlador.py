# Controlador del módulo Postulaciones del administrador
# Ver las postulaciones, aceptarlas o rechazarlas y designar voluntarios directamente

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

import config
from modelo import admin_postulacion_modelo as modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

OBSERVACION_MAX = 200

FILTROS = [
    ("pendiente", "Pendientes"),
    ("aceptada", "Aceptadas"),
    ("rechazada", "Rechazadas"),
    ("cancelada", "Canceladas"),
    (None, "Todas"),
]

ORIGENES = {"voluntario": "Se postuló", "administrador": "Designado"}


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class AdminPostulacionesControlador:
    def filtros(self):
        return FILTROS

    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")

    # lista
    def actividades_filtro(self):
        #Lista de actividades para el filtro de arriba
        if not self._es_admin():
            return self._sin_permiso()
        try:
            filas = modelo.listar_actividades_filtro()
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos=[(f["id_actividad"], f"{f['nombre']} ({formatos.fecha_corta(f['fecha'])})")
                                      for f in filas])

    def datos_lista(self, estado=None, id_actividad=None, texto=""):
        if not self._es_admin():
            return self._sin_permiso()
        texto = " ".join(texto.split())
        try:
            conteos = modelo.contar_por_estado(id_actividad)
            filas = modelo.listar(estado, id_actividad, texto)
        except ErrorMySQL as error:
            return _error_bd(error)
        conteos["todos"] = sum(conteos.values())
        datos = {
            "conteos": conteos,
            "filas": [{
                "id_postulacion": f["id_postulacion"],
                "voluntario": f["voluntario"].strip(),
                "actividad": f["actividad"],
                "postulacion": formatos.fecha_corta(f["fecha_postulacion"]),
                "origen": ORIGENES[f["origen"]],
                "estado": f["estado"],
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    # detalle
    def datos_detalle(self, id_postulacion):
        if not self._es_admin():
            return self._sin_permiso()
        try:
            p = modelo.obtener(id_postulacion)
        except ErrorMySQL as error:
            return _error_bd(error)
        if p is None:
            return Respuesta(False, "No encontrada", "Esa postulación ya no existe.")
        acciones = []
        if p["estado"] == "pendiente":
            acciones = [("aceptar", "Aceptar", "rojo"), ("rechazar", "Rechazar", "borde")]
        filas = [
            ("Voluntario", p["voluntario"].strip()),
            ("Teléfono", p["telefono"]),
            ("Actividad", p["actividad"]),
            ("Fecha", formatos.fecha_con_dia(p["fecha"])),
            ("Horario", formatos.rango_horas(p["hora_inicio"], p["hora_fin"])),
            ("Cupos", f"{p['aceptadas']} de {p['cupo']} ocupados"),
            ("Origen", ORIGENES[p["origen"]]),
            ("Postulada el", formatos.fecha_corta(p["fecha_postulacion"])),
            ("Resuelta el", formatos.fecha_corta(p["fecha_resolucion"]) if p["fecha_resolucion"] else "Aún no"),
            ("Motivo del voluntario", p["motivo"] or "-"),
            ("Observación", p["observacion"] or "-"),
        ]
        datos = {
            "id_postulacion": id_postulacion,
            "nombre": p["voluntario"].strip(),
            "actividad": p["actividad"],
            "estado": p["estado"],
            "filas": filas,
            "acciones": acciones,
        }
        return Respuesta(True, datos=datos)

    # aceptar y rechazar
    def _resolver(self, id_postulacion, nuevo_estado, observacion):
        if not self._es_admin():
            return self._sin_permiso()
        observacion = " ".join(observacion.split())
        if len(observacion) > OBSERVACION_MAX:
            return Respuesta(False, "Texto muy largo", f"Puede tener como máximo {OBSERVACION_MAX} caracteres.")
        admin = sesion.obtener()
        try:
            p = modelo.obtener(id_postulacion)
            if p is None:
                return Respuesta(False, "No encontrada", "Esa postulación ya no existe.")
            if p["estado"] != "pendiente":
                return Respuesta(False, "No se puede", f"Esta postulación ya está \"{p['estado']}\".")
            if nuevo_estado == "aceptada" and p["estado_voluntario"] != "aprobado":
                return Respuesta(False, "No se puede",
                                 "Este voluntario ya no está aprobado, por eso no se puede aceptar.")
            verbo, accion = ("aceptó", "Aceptar postulación") if nuevo_estado == "aceptada" \
                else ("rechazó", "Rechazar postulación")
            detalle = f"{admin['usuario']} {verbo} a {p['voluntario'].strip()} en {p['actividad']}"
            if observacion:
                detalle += ": " + observacion
            resultado = modelo.resolver(id_postulacion, nuevo_estado, observacion or None,
                                        admin["id_usuario"], accion, detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)

        if resultado == "ya":
            return Respuesta(False, "Ya fue resuelta", "Otro administrador resolvió esta postulación hace un momento.")
        if resultado == "actividad":
            return Respuesta(False, "No se puede aceptar", "La actividad ya no está programada.")
        if resultado == "cupo":
            return Respuesta(False, "Sin cupos", "La actividad ya no tiene cupos libres.")
        return Respuesta(True, "Listo", f"La postulación de {p['voluntario'].strip()} ahora está \"{nuevo_estado}\".",
                         tipo="info")

    def aceptar(self, id_postulacion):
        return self._resolver(id_postulacion, "aceptada", "")

    def rechazar(self, id_postulacion, observacion=""):
        return self._resolver(id_postulacion, "rechazada", observacion)

    # designar
    def actividades_para_designar(self):
        #Actividades programadas que todavía tienen cupos
        if not self._es_admin():
            return self._sin_permiso()
        try:
            filas = modelo.listar_actividades_programadas()
        except ErrorMySQL as error:
            return _error_bd(error)
        datos = [(f["id_actividad"], f"{f['nombre']} ({formatos.fecha_corta(f['fecha'])}) - "
                                     f"{f['aceptadas']}/{f['cupo']} cupos")
                 for f in filas if f["aceptadas"] < f["cupo"]]
        return Respuesta(True, datos=datos)

    def voluntarios_para_designar(self, id_actividad):
        #Voluntarios aprobados sin postulación en esa actividad
        if not self._es_admin():
            return self._sin_permiso()
        try:
            filas = modelo.listar_voluntarios_designables(id_actividad)
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos=[(f["id_voluntario"], f"{f['nombre'].strip()} - CI {f['cedula']}")
                                      for f in filas])

    def designar(self, id_voluntario, id_actividad):
        if not self._es_admin():
            return self._sin_permiso()
        if not id_actividad:
            return Respuesta(False, "Falta la actividad", "Elige una actividad.", errores={"actividad": "Elige una actividad."})
        if not id_voluntario:
            return Respuesta(False, "Falta el voluntario", "Elige un voluntario.", errores={"voluntario": "Elige un voluntario."})
        admin = sesion.obtener()
        try:
            resultado = modelo.designar(id_voluntario, id_actividad, admin["id_usuario"], admin["usuario"])
        except IntegrityError:
            return Respuesta(False, "Ya tiene postulación", "Ese voluntario ya tiene una postulación en esa actividad.")
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "actividad":
            return Respuesta(False, "No se puede", "La actividad ya no está programada.")
        if resultado == "voluntario":
            return Respuesta(False, "No se puede", "El voluntario ya no está aprobado.")
        if resultado == "cupo":
            return Respuesta(False, "Sin cupos", "La actividad ya no tiene cupos libres.")
        return Respuesta(True, "Listo", "El voluntario fue designado y ya está aceptado en la actividad.", tipo="info")
