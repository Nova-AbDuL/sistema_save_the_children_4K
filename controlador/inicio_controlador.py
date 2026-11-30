# Controlador de la pantalla de Inicio del administrador, junta los números del día
# Por atender son las cosas que esperan una decisión del administrador
# y cada una lleva al módulo donde se atiende

from datetime import date

from mysql.connector import Error as ErrorMySQL

import config
from modelo import asistencia_modelo, inicio_modelo as modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

NUMERO_ACTIVIDADES = 5
NUMERO_MOVIMIENTOS = 6


class InicioControlador:
    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    def datos_inicio(self):
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede ver el inicio.")
        try:
            n = modelo.contar()
            dinero = modelo.donado_este_mes()
            actividades = modelo.proximas_actividades(NUMERO_ACTIVIDADES)
            movimientos = modelo.ultimos_movimientos(NUMERO_MOVIMIENTOS)
            con_faltas = len(asistencia_modelo.listar_con_faltas(config.FALTAS_LIMITE))
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")

        # (icono, título, número, módulo al que lleva)
        por_atender = [
            ("voluntarios", "Voluntarios por aprobar", n["voluntarios_pendientes"], "voluntarios"),
            ("check", "Postulaciones pendientes", n["postulaciones_pendientes"], "postulaciones"),
            ("corazon", "Donaciones por confirmar", n["donaciones_pendientes"], "donaciones"),
            ("estrella", f"Avisos de {config.FALTAS_LIMITE} faltas", con_faltas, "asistencia"),
        ]
        donado = " · ".join(f"{d['moneda']} {float(d['total']):,.2f}" for d in dinero) or "Nada aún"
        resumen = [
            ("voluntarios", "Voluntarios aprobados", n["voluntarios_aprobados"]),
            ("calendario", "Actividades activas", n["actividades_activas"]),
            ("reloj", "Horas de voluntariado este mes", f"{float(n['horas_mes']):.1f}"),
            ("corazon", "Donado este mes", donado),
        ]
        usuario = sesion.obtener()
        datos = {
            "saludo": "Hola, " + usuario["nombre"].split()[0],
            "fecha": formatos.fecha_con_dia(date.today()),
            "por_atender": por_atender,
            "pendientes_total": sum(p[2] for p in por_atender),
            "resumen": resumen,
            "actividades": [{
                "nombre": a["nombre"],
                "cuando": "En curso ahora" if a["estado"] == "en_curso"
                else formatos.fecha_corta(a["fecha"]) + " · " + formatos.hora(a["hora_inicio"]),
                "cupos": f"{a['aceptados']}/{a['cupo']} cupos",
                "estado": a["estado"],
            } for a in actividades],
            "movimientos": [{
                "cuando": formatos.fecha_corta(m["fecha"]) + " " + m["fecha"].strftime("%H:%M"),
                "texto": f"{m['usuario']}: {m['detalle'] or m['accion']}",
            } for m in movimientos],
        }
        return Respuesta(True, datos=datos)
