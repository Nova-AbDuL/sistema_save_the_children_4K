# Controlador del Inicio del coordinador, sus actividades y los recojos pendientes

from datetime import date

from mysql.connector import Error as ErrorMySQL

import config
from modelo import coordinador_modelo as modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

NUMERO_ACTIVIDADES = 6


class InicioCoordinadorControlador:
    def datos_inicio(self):
        usuario = sesion.obtener()
        if usuario is None or usuario["id_rol"] != config.ROL_COORDINADOR or usuario.get("id_coordinador") is None:
            return Respuesta(False, "Sin permiso", "Solo un coordinador puede ver este inicio.")
        id_coordinador = usuario["id_coordinador"]
        try:
            n = modelo.resumen(id_coordinador)
            actividades = modelo.proximas_actividades(id_coordinador, NUMERO_ACTIVIDADES)
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")
        # (icono, título, número, pestaña a la que lleva)
        resumen = [
            ("estrella", "Actividades en curso", n["en_curso"], "asistencia"),
            ("calendario", "Actividades programadas", n["programadas"], None),
            ("corazon", "Recojos pendientes", n["recojos"], "recojos"),
        ]
        datos = {
            "saludo": "Hola, " + usuario["nombre"].split()[0],
            "fecha": formatos.fecha_con_dia(date.today()),
            "resumen": resumen,
            "actividades": [{
                "nombre": a["nombre"],
                "cuando": "En curso ahora" if a["estado"] == "en_curso"
                else formatos.fecha_corta(a["fecha"]) + " · " + formatos.hora(a["hora_inicio"]),
                "aceptados": f"{a['aceptados']} voluntarios aceptados",
                "estado": a["estado"],
            } for a in actividades],
        }
        return Respuesta(True, datos=datos)
