# Controlador del panel del voluntario
# Aquí están las reglas, quién puede postularse, cupos, validar el motivo, etc

from mysql.connector import Error as ErrorMySQL

from modelo import actividad_modelo, voluntario_modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

MOTIVO_MIN = 5
MOTIVO_MAX = 255

# Lo que significa cada estado
TEXTOS_ESTADOS = {
    "Tu cuenta": [
        ("pendiente", "Te registraste y un administrador aún está revisando tus datos. "
                      "Puedes ver las actividades, pero todavía no puedes postularte."),
        ("aprobado", "Tu cuenta fue aprobada. Ya puedes postularte a las actividades."),
        ("rechazado", "Tu registro no fue aceptado. Comunícate con la organización."),
        ("inactivo", "Tu cuenta está pausada. Comunícate con la organización para reactivarla."),
    ],
    "Tus postulaciones": [
        ("pendiente", "Enviaste tu postulación y el administrador aún no responde."),
        ("aceptada", "Fuiste aceptado: ¡te esperamos en la actividad!"),
        ("rechazada", "Esta vez no fue posible. Abajo verás el comentario del administrador."),
        ("cancelada", "La retiraste, la actividad se canceló o tu cuenta pasó a inactiva. Puedes volver a postularte."),
    ],
}

MENSAJES_CUENTA = {
    "pendiente": "Tu cuenta aún está pendiente de aprobación. Cuando un administrador la apruebe podrás postularte.",
    "rechazado": "Tu registro fue rechazado, por eso no puedes postularte.",
    "inactivo": "Tu cuenta está inactiva, por eso no puedes postularte.",
}


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class VoluntarioControlador:
    def textos_estados(self):
        return TEXTOS_ESTADOS

    def _id_voluntario(self):
        return sesion.obtener()["id_voluntario"]

    # pantalla de inicio (Actividades)
    def datos_inicio(self):
        #Todo lo que necesita la pantalla principal en una sola respuesta
        try:
            id_vol = self._id_voluntario()
            perfil = voluntario_modelo.obtener_perfil(id_vol)
            resumen = voluntario_modelo.obtener_resumen_horas(id_vol) or {}
            actividades = actividad_modelo.listar_abiertas(id_vol)
            postulaciones = actividad_modelo.listar_postulaciones(id_vol)
        except ErrorMySQL as error:
            return _error_bd(error)

        estado = perfil["estado"]
        datos = {
            "nombre": perfil["nombres"],
            "estado_cuenta": estado,
            "mensaje_cuenta": MENSAJES_CUENTA.get(estado, ""),
            "actividades_realizadas": int(resumen.get("actividades_realizadas") or 0),
            "total_horas": formatos.horas_texto(resumen.get("total_horas")),
            "pendientes": sum(1 for p in postulaciones if p["estado"] == "pendiente"),
            "total_postulaciones": len(postulaciones),
            "actividades": [self._preparar_actividad(a, estado) for a in actividades],
            "postulaciones": [self._preparar_postulacion(p) for p in postulaciones],
        }
        return Respuesta(True, datos=datos)

    def _preparar_actividad(self, a, estado_cuenta):
        #Agrega a cada actividad los textos y qué botón se muestra
        libres = max(a["cupo"] - a["aceptados"], 0)
        accion, texto_boton = self._decidir_boton(estado_cuenta, a, libres)
        return {
            "id_actividad": a["id_actividad"],
            "nombre": a["nombre"],
            "descripcion": a["descripcion"],
            "categoria": a["categoria"],
            "color": a["color"],
            "imagen": a["imagen"],
            "estado": a["estado"],
            "dia": a["fecha"].day,
            "mes": formatos.MESES[a["fecha"].month - 1].upper(),
            "fecha_texto": formatos.fecha_con_dia(a["fecha"]),
            "horario": formatos.rango_horas(a["hora_inicio"], a["hora_fin"]),
            "lugar": f"{a['lugar']}, {a['macrodistrito']}",
            "cupos_texto": f"{libres} cupos libres de {a['cupo']}" if libres > 0 else "Cupo completo",
            "mi_estado": a["mi_estado"],
            "accion": accion,  # postular, bloqueado o ya_postulo
            "texto_boton": texto_boton,
        }

    def _decidir_boton(self, estado_cuenta, a, libres):
        if a["mi_estado"] is not None:
            return "ya_postulo", ""
        if estado_cuenta != "aprobado":
            return "bloqueado", "Cuenta sin aprobar"
        if a["estado"] != "programada":
            return "bloqueado", "Ya comenzó"
        if libres == 0:
            return "bloqueado", "Cupo completo"
        return "postular", "Postularme"

    def _preparar_postulacion(self, p):
        return {
            "id_postulacion": p["id_postulacion"],
            "nombre": p["nombre"],
            "estado": p["estado"],
            "color": p["color"],
            "imagen": p["imagen"],
            "fecha_texto": formatos.fecha_corta(p["fecha"]),
            "horario": formatos.rango_horas(p["hora_inicio"], p["hora_fin"]),
            "lugar": p["lugar"],
            "enviada": formatos.fecha_corta(p["fecha_postulacion"]),
            "resuelta": formatos.fecha_corta(p["fecha_resolucion"]) if p["fecha_resolucion"] else "",
            "observacion": p["observacion"] or "",  # comentario del administrador
            "designado": p["origen"] == "administrador",
            "puede_retirar": p["estado"] == "pendiente",
        }

    # postularse
    def postular(self, id_actividad, motivo):
        motivo = motivo.strip()
        if len(motivo) < MOTIVO_MIN:
            return Respuesta(False, "Falta el motivo",
                             f"Cuéntanos por qué quieres participar (mínimo {MOTIVO_MIN} letras).",
                             errores={"motivo": "Muy corto"})
        if len(motivo) > MOTIVO_MAX:
            return Respuesta(False, "Motivo muy largo",
                             f"El motivo puede tener como máximo {MOTIVO_MAX} caracteres.",
                             errores={"motivo": "Muy largo"})
        try:
            id_vol = self._id_voluntario()
            perfil = voluntario_modelo.obtener_perfil(id_vol)
            actividad = actividad_modelo.buscar_actividad(id_actividad)

            # Reglas, el botón de la vista ya las respeta pero aquí se revisan otra vez
            if perfil["estado"] != "aprobado":
                return Respuesta(False, "No puedes postularte", MENSAJES_CUENTA.get(perfil["estado"], ""))
            if actividad is None:
                return Respuesta(False, "Actividad no encontrada", "Esa actividad ya no existe.")
            if actividad["estado"] != "programada":
                return Respuesta(False, "No disponible", "Solo se puede postular a actividades programadas.")
            if actividad_modelo.existe_postulacion(id_vol, id_actividad):
                return Respuesta(False, "Ya te postulaste", "Ya enviaste una postulación a esta actividad.")
            if actividad["aceptados"] >= actividad["cupo"]:
                return Respuesta(False, "Cupo completo", "Esta actividad ya no tiene cupos libres.")

            actividad_modelo.crear_postulacion(id_vol, id_actividad, motivo)
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, "¡Postulación enviada!",
                         "Tu postulación a \"" + actividad["nombre"] + "\" quedó pendiente.\n"
                         "Un administrador la revisará pronto.", tipo="info")

    def retirar(self, id_postulacion):
        try:
            postulacion = actividad_modelo.buscar_postulacion(id_postulacion)
            if postulacion is None or postulacion["id_voluntario"] != self._id_voluntario():
                return Respuesta(False, "No encontrada", "No se encontró esa postulación.")
            if postulacion["estado"] != "pendiente":
                return Respuesta(False, "No se puede retirar",
                                 "Solo puedes retirar postulaciones que siguen pendientes.")
            actividad_modelo.cancelar_postulacion(id_postulacion)
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, "Postulación retirada", "Tu postulación fue retirada.", tipo="info")

    # mis postulaciones
    def datos_postulaciones(self):
        try:
            filas = actividad_modelo.listar_postulaciones(self._id_voluntario())
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos=[self._preparar_postulacion(p) for p in filas])

    # mis horas
    def datos_horas(self):
        try:
            id_vol = self._id_voluntario()
            resumen = voluntario_modelo.obtener_resumen_horas(id_vol) or {}
            filas = voluntario_modelo.listar_horas(id_vol)
        except ErrorMySQL as error:
            return _error_bd(error)
        datos = {
            "actividades_realizadas": int(resumen.get("actividades_realizadas") or 0),
            "total_horas": formatos.horas_texto(resumen.get("total_horas")),
            "filas": [(f["nombre"], formatos.fecha_corta(f["fecha"]), f["lugar"],
                       formatos.horas_texto(f["horas"])) for f in filas],
        }
        return Respuesta(True, datos=datos)

    # mi perfil
    def datos_perfil(self):
        try:
            p = voluntario_modelo.obtener_perfil(self._id_voluntario())
        except ErrorMySQL as error:
            return _error_bd(error)
        nombre = " ".join([p["nombres"], p["apellido_paterno"], p["apellido_materno"] or ""]).strip()
        datos = {
            "nombre": nombre,
            "estado": p["estado"],
            "secciones": formatos.perfil_en_secciones(p),
        }
        return Respuesta(True, datos=datos)
