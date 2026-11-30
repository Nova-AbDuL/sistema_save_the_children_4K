# Controlador del módulo Voluntarios del administrador
# Listar, buscar, ver el detalle y aprobar, rechazar, desactivar o reactivar

from mysql.connector import Error as ErrorMySQL

import config
from controlador import documentos_admin
from modelo import asistencia_modelo, evaluacion_modelo, falta_modelo, voluntario_modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

MOTIVO_MAX = 200

# (clave, texto que se muestra), el filtro None es todos
FILTROS = [
    ("pendiente", "Pendientes"),
    ("aprobado", "Aprobados"),
    ("rechazado", "Rechazados"),
    ("inactivo", "Inactivos"),
    (None, "Todos"),
]

# Acciones de un solo paso
# Cada una dice desde qué estado, a qué estado pasa, si la cuenta queda activa y qué se anota en la bitácora
# Aprobar o rechazar no está aquí, se hace con la evaluación de admisión
# Reactivar tampoco, pide un motivo
ACCIONES = {
    "desactivar": dict(desde="aprobado",  hacia="inactivo",  activa=0, bitacora="Desactivar voluntario",
                       verbo="desactivó", decide=False, texto="Desactivar", estilo="borde"),
}

# Evaluación de admisión (clave en la base, texto que se muestra)
SI_NO = ["Sí", "No"]
NIVELES = [("secundaria", "Secundaria"), ("tecnico", "Técnico"), ("universitario", "Universitario"),
           ("profesional", "Profesional"), ("otro", "Otro")]
SITUACIONES = [("estudiante", "Estudiante"), ("trabaja", "Trabaja"), ("estudia_y_trabaja", "Estudia y trabaja"),
               ("sin_empleo", "Sin empleo"), ("otro", "Otro")]
DECISIONES = [("aprobar", "Aprobar"), ("rechazar", "Rechazar")]
ESTADOS_FALTA = {"vigente": "Vigente", "justificada": "Justificada", "corregida": "Corregida",
                 "anulada": "Anulada por reactivación"}


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


def _nombre_completo(fila):
    return documentos_admin.nombre_completo(fila)


class AdminVoluntariosControlador:
    # Las listas de la ventana de evaluación salen de aquí
    SI_NO = SI_NO
    NIVELES = [texto for _, texto in NIVELES]
    SITUACIONES = [texto for _, texto in SITUACIONES]
    DECISIONES = [texto for _, texto in DECISIONES]

    def filtros(self):
        return FILTROS

    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    # lista
    def datos_lista(self, estado=None, texto=""):
        """Devuelve los conteos de cada estado y las filas que cumplen el filtro y la búsqueda"""
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede ver esta pantalla.")
        texto = " ".join(texto.split())
        try:
            conteos = voluntario_modelo.contar_por_estado()
            filas = voluntario_modelo.listar_para_admin(estado, texto)
        except ErrorMySQL as error:
            return _error_bd(error)
        conteos["todos"] = sum(conteos.values())
        datos = {
            "conteos": conteos,
            "filas": [{
                "id_voluntario": f["id_voluntario"],
                "nombre": _nombre_completo(f),
                "cedula": f"{f['cedula']} {f['extension_cedula']}",
                "telefono": f["telefono"],
                "registro": formatos.fecha_corta(f["fecha_registro"]),
                "estado": f["estado"],
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    # detalle
    def datos_detalle(self, id_voluntario):
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede ver esta pantalla.")
        try:
            perfil = voluntario_modelo.obtener_perfil(id_voluntario)
            faltas = asistencia_modelo.contar_faltas(id_voluntario) if perfil and perfil["estado"] == "aprobado" else None
        except ErrorMySQL as error:
            return _error_bd(error)
        if perfil is None:
            return Respuesta(False, "No encontrado", "Ese voluntario ya no existe.")
        acciones = [(clave, a["texto"], a["estilo"]) for clave, a in ACCIONES.items()
                    if a["desde"] == perfil["estado"]]
        if perfil["estado"] == "pendiente":
            acciones = [("evaluar", "Evaluar solicitud", "rojo")]
        if perfil["estado"] == "inactivo":
            acciones = [("reactivar", "Reactivar", "rojo")]
        secciones = formatos.perfil_en_secciones(perfil)
        if faltas is not None:
            secciones.append(("Asistencia", [("Faltas sin justificar", f"{faltas} de {config.FALTAS_LIMITE}")]))
        secciones += self._secciones_historial(id_voluntario)
        datos = {
            "id_voluntario": id_voluntario,
            "nombre": _nombre_completo(perfil),
            "estado": perfil["estado"],
            "secciones": secciones,
            "acciones": acciones,
            "documentos": documentos_admin.lista(perfil["id_usuario"]),
        }
        return Respuesta(True, datos=datos)

    @staticmethod
    def _secciones_historial(id_voluntario):
        #Evaluación de admisión, faltas y reactivaciones listos para mostrar
        secciones = []
        ev = evaluacion_modelo.obtener(id_voluntario)
        if ev is not None:
            textos_nivel, textos_sit = dict(NIVELES), dict(SITUACIONES)
            filas = [("Disponibilidad", "Sí" if ev["tiene_disponibilidad"] else "No"),
                     ("Antecedentes", "Verificados" if ev["antecedentes_verificados"] else "Sin verificar"),
                     ("Nivel educativo", textos_nivel[ev["nivel_educativo"]]),
                     ("Situación laboral", textos_sit[ev["situacion_laboral"]]),
                     ("Resultado automático", dict(DECISIONES)[ev["resultado_automatico"]]),
                     ("Decisión final", dict(DECISIONES)[ev["decision_final"]])]
            if ev["motivo_cambio"]:
                filas.append(("Motivo del cambio", ev["motivo_cambio"]))
            filas.append(("Evaluó", f"{ev['admin']} ({formatos.fecha_corta(ev['fecha_evaluacion'])})"))
            secciones.append(("Evaluación de admisión", filas))
        faltas = falta_modelo.listar_faltas(id_voluntario)
        if faltas:
            secciones.append(("Historial de faltas", [
                (formatos.fecha_corta(f["fecha"]), f"{f['actividad']}: {ESTADOS_FALTA[f['estado']]}")
                for f in faltas[:10]]))
        reactivaciones = falta_modelo.listar_reactivaciones(id_voluntario)
        if reactivaciones:
            secciones.append(("Reactivaciones", [
                (formatos.fecha_corta(r["fecha"]),
                 f"{r['motivo']} ({r['faltas_anuladas']} faltas anuladas, por {r['admin']})")
                for r in reactivaciones]))
        return secciones

    # documentos
    def abrir_documento(self, id_usuario, tipo):
        return documentos_admin.abrir(id_usuario, tipo)

    def verificar_documento(self, id_usuario, tipo):
        return documentos_admin.verificar(id_usuario, tipo)

    # evaluación de admisión
    @staticmethod
    def _clave(opciones, texto):
        #Pasa del texto mostrado a la clave de la base, o None
        for clave, t in opciones:
            if t == texto:
                return clave
        return None

    def _calcular(self, id_voluntario, perfil, disponibilidad):
        #Resultado automático, aprueba solo si CI y antecedentes están verificados y tiene disponibilidad
        #Devuelve (resultado, razones, documentos_ok)
        faltan = documentos_admin.faltan_verificar(perfil["id_usuario"])
        razones = []
        if faltan:
            razones.append("Falta verificar: " + ", ".join(faltan))
        if disponibilidad != "Sí":
            razones.append("No tiene disponibilidad" if disponibilidad == "No" else "Falta indicar la disponibilidad")
        return ("aprobar" if not razones else "rechazar"), razones, faltan

    def datos_evaluacion(self, id_voluntario):
        #Lo que muestra la ventana de evaluación al abrirse
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")
        try:
            perfil = voluntario_modelo.obtener_perfil(id_voluntario)
            if perfil is None:
                return Respuesta(False, "No encontrado", "Ese voluntario ya no existe.")
            if perfil["estado"] != "pendiente":
                return Respuesta(False, "No se puede", "Solo se evalúan las solicitudes pendientes.")
            faltan = documentos_admin.faltan_verificar(perfil["id_usuario"])
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos={"nombre": _nombre_completo(perfil), "faltan_documentos": faltan})

    def sugerencia(self, id_voluntario, valores):
        #Resultado automático según lo que se lleva escrito
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")
        try:
            perfil = voluntario_modelo.obtener_perfil(id_voluntario)
            if perfil is None:
                return Respuesta(False, "No encontrado", "Ese voluntario ya no existe.")
            resultado, razones, _ = self._calcular(id_voluntario, perfil, valores.get("disponibilidad", ""))
        except ErrorMySQL as error:
            return _error_bd(error)
        texto = dict(DECISIONES)[resultado]
        if razones:
            texto += " (" + "; ".join(razones) + ")"
        return Respuesta(True, datos={"resultado": resultado, "texto": texto})

    def evaluar(self, id_voluntario, valores):
        #Guarda la evaluación y aprueba o rechaza la solicitud
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")
        errores = {}
        disponibilidad = valores.get("disponibilidad", "")
        if disponibilidad not in SI_NO:
            errores["disponibilidad"] = "Indica si tiene disponibilidad."
        nivel = self._clave(NIVELES, valores.get("nivel", ""))
        if nivel is None:
            errores["nivel"] = "Elige el nivel educativo."
        situacion = self._clave(SITUACIONES, valores.get("situacion", ""))
        if situacion is None:
            errores["situacion"] = "Elige la situación laboral."
        decision = self._clave(DECISIONES, valores.get("decision", ""))
        if decision is None:
            errores["decision"] = "Elige la decisión final."
        motivo = " ".join(valores.get("motivo", "").split())
        if len(motivo) > MOTIVO_MAX:
            errores["motivo"] = f"Puede tener como máximo {MOTIVO_MAX} caracteres."
        if errores:
            return Respuesta(False, "Revisa los datos", "Hay datos que faltan o no son válidos.", errores=errores)

        admin = sesion.obtener()
        try:
            perfil = voluntario_modelo.obtener_perfil(id_voluntario)
            if perfil is None:
                return Respuesta(False, "No encontrado", "Ese voluntario ya no existe.")
            if perfil["estado"] != "pendiente":
                return Respuesta(False, "No se puede", "Solo se evalúan las solicitudes pendientes.")
            automatico, _, faltan = self._calcular(id_voluntario, perfil, disponibilidad)
            if decision == "aprobar" and faltan:
                return Respuesta(False, "Faltan documentos",
                                 "Antes de aprobar hay que verificar estos documentos:\n- " + "\n- ".join(faltan))
            if decision != automatico and len(motivo) < 5:
                return Respuesta(False, "Falta el motivo", "Tu decisión es distinta del resultado automático. "
                                 "Escribe el motivo del cambio (mínimo 5 caracteres).",
                                 errores={"motivo": "Obligatorio: la decisión cambia el resultado automático."})
            nombre = _nombre_completo(perfil)
            detalle = (f"{admin['usuario']} {'aprobó' if decision == 'aprobar' else 'rechazó'} a {nombre} "
                       f"(automático: {dict(DECISIONES)[automatico].lower()})")
            if motivo:
                detalle += ": " + motivo
            hecho = evaluacion_modelo.registrar(id_voluntario, dict(
                tiene_disponibilidad=1 if disponibilidad == "Sí" else 0,
                antecedentes_verificados=0 if any("antecedentes" in t.lower() for t in faltan) else 1,
                nivel_educativo=nivel, situacion_laboral=situacion, resultado_automatico=automatico,
                decision_final=decision, motivo_cambio=motivo if decision != automatico else None),
                admin["id_usuario"], detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)
        if not hecho:
            return Respuesta(False, "Ya fue modificado", "Otro administrador evaluó a este voluntario hace un momento. "
                                                          "Se actualizará la lista.")
        estado = "aprobado" if decision == "aprobar" else "rechazado"
        return Respuesta(True, "Listo", f"{nombre} ahora está \"{estado}\".", tipo="info")

    # reactivar
    def reactivar(self, id_voluntario, motivo):
        #Reactiva a un voluntario dado de baja
        #El motivo es obligatorio y sus faltas vigentes quedan anuladas
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")
        motivo = " ".join(motivo.split())
        if len(motivo) < 5:
            return Respuesta(False, "Falta el motivo", "Escribe por qué se reactiva al voluntario (mínimo 5 caracteres).")
        if len(motivo) > MOTIVO_MAX:
            return Respuesta(False, "Motivo muy largo", f"El motivo puede tener como máximo {MOTIVO_MAX} caracteres.")
        admin = sesion.obtener()
        try:
            perfil = voluntario_modelo.obtener_perfil(id_voluntario)
            if perfil is None:
                return Respuesta(False, "No encontrado", "Ese voluntario ya no existe.")
            if perfil["estado"] != "inactivo":
                return Respuesta(False, "No se puede", "Solo se reactivan los voluntarios dados de baja.")
            nombre = _nombre_completo(perfil)
            detalle = f"{admin['usuario']} reactivó a {nombre}: {motivo}"
            anuladas = voluntario_modelo.reactivar(id_voluntario, admin["id_usuario"], motivo, detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)
        if anuladas is None:
            return Respuesta(False, "Ya fue modificado", "Otro administrador cambió a este voluntario hace un momento. "
                                                          "Se actualizará la lista.")
        mensaje = f"{nombre} ahora está \"aprobado\"."
        if anuladas:
            mensaje += f"\nSus {anuladas} faltas quedaron anuladas (siguen en su historial)."
        return Respuesta(True, "Listo", mensaje, tipo="info")

    # desactivar
    def cambiar_estado(self, id_voluntario, clave_accion, motivo=""):
        #Acciones de un solo paso, por ahora solo desactivar
        if not self._es_admin():
            return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")
        accion = ACCIONES.get(clave_accion)
        if accion is None:
            return Respuesta(False, "Acción no válida", "Esa acción no existe.")
        motivo = " ".join(motivo.split())
        if len(motivo) > MOTIVO_MAX:
            return Respuesta(False, "Motivo muy largo", f"El motivo puede tener como máximo {MOTIVO_MAX} caracteres.")

        admin = sesion.obtener()
        try:
            perfil = voluntario_modelo.obtener_perfil(id_voluntario)
            if perfil is None:
                return Respuesta(False, "No encontrado", "Ese voluntario ya no existe.")
            if perfil["estado"] != accion["desde"]:
                return Respuesta(False, "No se puede",
                                 f"Este voluntario está \"{perfil['estado']}\", y eso solo se puede hacer "
                                 f"con voluntarios \"{accion['desde']}\".")
            nombre = _nombre_completo(perfil)
            cancela = voluntario_modelo.contar_postulaciones_vigentes(id_voluntario) if accion["hacia"] == "inactivo" else 0
            detalle = f"{admin['usuario']} {accion['verbo']} a {nombre}"
            if motivo:
                detalle += ": " + motivo
            if cancela:
                detalle += f". Postulaciones canceladas: {cancela}"
            hecho = voluntario_modelo.cambiar_estado(
                id_voluntario, accion["desde"], accion["hacia"], accion["activa"],
                admin["id_usuario"] if accion["decide"] else None,
                admin["id_usuario"], accion["bitacora"], detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)

        if not hecho:
            return Respuesta(False, "Ya fue modificado", "Otro administrador cambió a este voluntario hace un momento. "
                                                          "Se actualizará la lista.")
        mensaje = f"{nombre} ahora está \"{accion['hacia']}\"."
        if cancela:
            mensaje += f"\nSe cancelaron {cancela} postulaciones a actividades programadas y sus cupos quedaron libres."
        return Respuesta(True, "Listo", mensaje, tipo="info")
