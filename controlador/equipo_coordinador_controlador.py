# Controlador Voluntarios del coordinador, añadir voluntarios a sus actividades

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

import config
from modelo import admin_postulacion_modelo, asistencia_modelo, equipo_modelo as modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

ORIGENES = {"voluntario": "Se postuló", "administrador": "Lo designó un administrador",
            "coordinador": "Lo añadió un coordinador"}


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class EquipoCoordinadorControlador:
    @staticmethod
    def _id_coordinador():
        usuario = sesion.obtener()
        if usuario is None or usuario["id_rol"] != config.ROL_COORDINADOR:
            return None
        return usuario.get("id_coordinador")

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un coordinador puede ver sus actividades.")

    def _revisar(self, id_actividad):
        """Devuelve (id_coordinador, None) si puede trabajar con la actividad o (None, error)"""
        id_coordinador = self._id_coordinador()
        if id_coordinador is None:
            return None, self._sin_permiso()
        if not asistencia_modelo.es_coordinador_de(id_actividad, id_coordinador):
            return None, Respuesta(False, "Sin permiso", "Esa actividad no está asignada a ti.")
        return id_coordinador, None

    # lista
    def datos_lista(self):
        id_coordinador = self._id_coordinador()
        if id_coordinador is None:
            return self._sin_permiso()
        try:
            filas = modelo.actividades_programadas(id_coordinador)
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos={"filas": [{
            "id_actividad": f["id_actividad"],
            "nombre": f["nombre"],
            "fecha": formatos.fecha_corta(f["fecha"]),
            "horario": formatos.rango_horas(f["hora_inicio"], f["hora_fin"]),
            "cupos": f"{f['aceptados']} de {f['cupo']}",
        } for f in filas]})

    # detalle
    def datos_detalle(self, id_actividad):
        try:
            _, error = self._revisar(id_actividad)
            if error:
                return error
            actividad = modelo.obtener_actividad(id_actividad)
            aceptados = modelo.listar_aceptados(id_actividad) if actividad else []
        except ErrorMySQL as error:
            return _error_bd(error)
        if actividad is None or actividad["estado"] != "programada":
            return Respuesta(False, "No disponible", "Esa actividad ya no está programada.")
        libres = actividad["cupo"] - actividad["aceptados"]
        datos = {
            "id_actividad": id_actividad,
            "titulo": actividad["nombre"],
            "estado": "programada",
            "cupos": f"{actividad['aceptados']} de {actividad['cupo']} cupos ocupados",
            "acciones": [("anadir", "Añadir voluntario", "rojo")] if libres > 0 else [],
            "aviso": "" if libres > 0 else "El cupo está lleno: no se pueden añadir más voluntarios.",
            "voluntarios": [(f["nombre"].strip(), f"CI {f['cedula']} - {ORIGENES[f['origen']]}") for f in aceptados],
        }
        return Respuesta(True, datos=datos)

    # añadir
    def voluntarios_disponibles(self, id_actividad):
        #Voluntarios aprobados que todavía no están en la actividad
        try:
            _, error = self._revisar(id_actividad)
            if error:
                return error
            filas = admin_postulacion_modelo.listar_voluntarios_designables(id_actividad)
        except ErrorMySQL as error:
            return _error_bd(error)
        if not filas:
            return Respuesta(False, "Sin voluntarios", "No hay voluntarios aprobados que puedas añadir a esta actividad.")
        return Respuesta(True, datos=[(f["id_voluntario"], f"{f['nombre'].strip()} - CI {f['cedula']}")
                                      for f in filas])

    def anadir(self, id_actividad, id_voluntario):
        if not id_voluntario:
            return Respuesta(False, "Falta el voluntario", "Elige un voluntario.")
        usuario = sesion.obtener()
        try:
            _, error = self._revisar(id_actividad)
            if error:
                return error
            resultado = admin_postulacion_modelo.designar(id_voluntario, id_actividad, usuario["id_usuario"],
                                                          usuario["usuario"], origen="coordinador")
        except IntegrityError:
            return Respuesta(False, "Ya tiene postulación", "Ese voluntario ya tiene una postulación en esa actividad.")
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "actividad":
            return Respuesta(False, "No se puede", "La actividad ya no está programada.")
        if resultado == "voluntario":
            return Respuesta(False, "No se puede", "El voluntario ya no está aprobado.")
        if resultado == "cupo":
            return Respuesta(False, "Cupo lleno", "La actividad ya no tiene cupos libres.")
        return Respuesta(True, "Listo", "El voluntario quedó añadido a la actividad.", tipo="info")
