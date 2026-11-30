# Controlador del módulo Asistencia del administrador

from mysql.connector import Error as ErrorMySQL

import config
from modelo import asistencia_modelo as modelo
from modelo import voluntario_modelo
from utilidades import formatos, sesion, validaciones as val
from utilidades.respuesta import Respuesta

FILTROS = [("en_curso", "En curso"), ("finalizada", "Finalizadas")]

# (clave en la base, texto que se muestra)
ESTADOS = [("presente", "Presente"), ("ausente", "Ausente"), ("justificada", "Justificada")]
CLAVE_DE = {texto: clave for clave, texto in ESTADOS}
TEXTO_DE = {clave: texto for clave, texto in ESTADOS}

OBSERVACION_MAX = 150
MOTIVO_MAX = 200


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class AsistenciaControlador:
    def filtros(self):
        return FILTROS

    def textos_estado(self):
        #Textos de la lista de cada voluntario
        return [texto for _, texto in ESTADOS]

    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    # Puntos que cambia AsistenciaCoordinadorControlador
    # El coordinador solo marca la asistencia de sus actividades y no puede justificar faltas
    def _autorizado(self):
        #Revisa si quien tiene la sesión puede ver y marcar asistencia
        return self._es_admin()

    def _id_coordinador(self):
        #None es que ve todas las actividades (administrador)
        return None

    def _puede_en(self, id_actividad):
        #Revisa si puede trabajar con esta actividad
        return True

    def _revisar_permiso_fila(self, fila, fila_bd):
        #Devuelve un mensaje de error si no puede guardar esa fila, o vacío si puede
        return ""

    def _aviso_limite(self, llegaron):
        return ("Atención: llegaron al límite de " + str(config.FALTAS_LIMITE) + " faltas sin justificar:\n- "
                + "\n- ".join(llegaron) + "\nDecide en el aviso de arriba: dar de baja o reactivar.")

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")

    # lista de actividades
    def datos_lista(self, estado="en_curso"):
        if not self._autorizado():
            return self._sin_permiso()
        try:
            conteos = modelo.contar_por_estado(self._id_coordinador())
            filas = modelo.listar_actividades(estado, self._id_coordinador())
        except ErrorMySQL as error:
            return _error_bd(error)
        datos = {
            "conteos": conteos,
            "filas": [{
                "id_actividad": f["id_actividad"],
                "nombre": f["nombre"],
                "fecha": formatos.fecha_corta(f["fecha"]),
                "horario": formatos.rango_horas(f["hora_inicio"], f["hora_fin"]),
                "marcados": f"{f['marcados']} de {f['aceptados']} marcados",
                "completa": f["aceptados"] > 0 and f["marcados"] == f["aceptados"],
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    # hoja de asistencia
    def datos_hoja(self, id_actividad):
        if not self._autorizado():
            return self._sin_permiso()
        try:
            if not self._puede_en(id_actividad):
                return Respuesta(False, "Sin permiso", "No tienes asignada esta actividad.")
            a = modelo.obtener_actividad(id_actividad)
            filas = modelo.listar_hoja(id_actividad) if a else []
        except ErrorMySQL as error:
            return _error_bd(error)
        if a is None:
            return Respuesta(False, "No encontrada", "Esa actividad ya no existe.")
        datos = {
            "id_actividad": id_actividad,
            "nombre": a["nombre"],
            "estado": a["estado"],
            "editable": a["estado"] == "en_curso",
            "fecha_texto": formatos.fecha_con_dia(a["fecha"]),
            "horario": formatos.rango_horas(a["hora_inicio"], a["hora_fin"]),
            "hora_inicio": formatos.hora(a["hora_inicio"]),  # se proponen al marcar Presente
            "hora_fin": formatos.hora(a["hora_fin"]),
            "filas": [{
                "id_postulacion": f["id_postulacion"],
                "nombre": f["nombre"].strip(),
                "estado": TEXTO_DE.get(f["estado"], ""),
                "entrada": formatos.hora(f["hora_entrada"]) if f["hora_entrada"] is not None else "",
                "salida": formatos.hora(f["hora_salida"]) if f["hora_salida"] is not None else "",
                "observacion": f["observacion"] or "",
                "faltas": int(f["faltas"] or 0),
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    def guardar(self, id_actividad, filas):
        #filas es una lista de diccionarios tal como están en pantalla
        #Revisa todas las filas, si alguna tiene error no se guarda nada
        #y Respuesta.errores dice cuáles
        if not self._autorizado():
            return self._sin_permiso()
        admin = sesion.obtener()
        try:
            if not self._puede_en(id_actividad):
                return Respuesta(False, "Sin permiso", "No tienes asignada esta actividad.")
            actividad = modelo.obtener_actividad(id_actividad)
            hoja = {f["id_postulacion"]: f for f in modelo.listar_hoja(id_actividad)} if actividad else {}
        except ErrorMySQL as error:
            return _error_bd(error)
        if actividad is None:
            return Respuesta(False, "No encontrada", "Esa actividad ya no existe.")
        if actividad["estado"] != "en_curso":
            return Respuesta(False, "No se puede",
                             "La asistencia solo se puede marcar mientras la actividad está en curso.")

        limpias, errores = [], {}
        for fila in filas:
            id_post = fila["id_postulacion"]
            if id_post not in hoja:
                return Respuesta(False, "Datos no válidos", "Hay un voluntario que ya no está aceptado en esta actividad.")
            if fila["estado"] == "":
                continue  # sin marcar, todavía no se guarda
            error = self._revisar_permiso_fila(fila, hoja[id_post])
            if error == "omitir":
                continue  # fila que este usuario no puede cambiar y no cambió
            if error:
                errores[id_post] = error
                continue
            fila_limpia, error = self._revisar_fila(fila)
            if error:
                errores[id_post] = error
            else:
                fila_limpia["id_postulacion"] = id_post
                limpias.append(fila_limpia)

        if errores:
            cantidad = len(errores)
            texto = "Hay 1 voluntario con un problema." if cantidad == 1 else f"Hay {cantidad} voluntarios con problemas."
            return Respuesta(False, "Revisa la asistencia", texto + " Revisa los marcados en rojo.", errores=errores)
        if not limpias:
            return Respuesta(False, "Nada que guardar", "Marca a al menos un voluntario como presente, ausente o justificado.")

        conteo = {clave: sum(1 for f in limpias if f["estado"] == clave) for clave, _ in ESTADOS}
        detalle = (f"{admin['usuario']} guardó la asistencia de {actividad['nombre']}: {conteo['presente']} presentes, "
                   f"{conteo['ausente']} ausentes, {conteo['justificada']} justificadas")
        try:
            hecho = modelo.guardar_hoja(id_actividad, limpias, admin["id_usuario"], detalle[:255])
            if not hecho:
                return Respuesta(False, "Ya fue modificada", "La actividad cambió de estado hace un momento. Se actualizará.")
            # Revisa si alguien llegó al límite de faltas con este guardado
            llegaron = []
            for f in limpias:
                if f["estado"] == "ausente":
                    faltas = modelo.contar_faltas(hoja[f["id_postulacion"]]["id_voluntario"])
                    if faltas >= config.FALTAS_LIMITE:
                        llegaron.append(f"{hoja[f['id_postulacion']]['nombre'].strip()} ({faltas} faltas)")
        except ErrorMySQL as error:
            return _error_bd(error)

        mensaje = "La asistencia se guardó."
        if llegaron:
            mensaje += "\n\n" + self._aviso_limite(llegaron)
        return Respuesta(True, "Asistencia guardada", mensaje, tipo="info", datos={"llegaron": llegaron})

    def _revisar_fila(self, fila):
        #Devuelve (datos_limpios, mensaje_de_error)
        estado = CLAVE_DE.get(fila["estado"])
        if estado is None:
            return None, "Elige presente, ausente o justificada."
        observacion = " ".join(fila["observacion"].split())
        if len(observacion) > OBSERVACION_MAX:
            return None, f"La observación puede tener como máximo {OBSERVACION_MAX} caracteres."
        limpia = {"estado": estado, "hora_entrada": None, "hora_salida": None, "observacion": observacion or None}

        if estado == "justificada" and len(observacion) < 5:
            return None, "Escribe el motivo de la justificación (mínimo 5 caracteres)."
        if estado == "presente":
            entrada, error = val.validar_hora(fila["entrada"], "la hora de entrada")
            if error:
                return None, "Entrada: " + str(error)
            limpia["hora_entrada"] = entrada
            if fila["salida"].strip() != "":
                salida, error = val.validar_hora(fila["salida"], "la hora de salida")
                if error:
                    return None, "Salida: " + str(error)
                if salida <= entrada:
                    return None, "La salida debe ser después de la entrada."
                limpia["hora_salida"] = salida
        return limpia, ""

    # faltas
    def datos_avisos(self):
        #Voluntarios aprobados que llegaron al límite de faltas sin justificar
        if not self._es_admin():
            return self._sin_permiso()
        try:
            filas = modelo.listar_con_faltas(config.FALTAS_LIMITE)
        except ErrorMySQL as error:
            return _error_bd(error)
        datos = {
            "limite": config.FALTAS_LIMITE,
            "filas": [{"id_voluntario": f["id_voluntario"], "nombre": f["nombre"].strip(),
                       "cedula": f["cedula"], "faltas": int(f["faltas"])} for f in filas],
        }
        return Respuesta(True, datos=datos)

    def dar_de_baja(self, id_voluntario):
        #Pasa al voluntario a inactivo y desactiva su cuenta, decide el administrador
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        try:
            v = modelo.obtener_voluntario(id_voluntario)
            if v is None or v["estado"] != "aprobado":
                return Respuesta(False, "No se puede", "Ese voluntario ya no está aprobado.")
            faltas = modelo.contar_faltas(id_voluntario)
            cancela = voluntario_modelo.contar_postulaciones_vigentes(id_voluntario)
            detalle = f"{admin['usuario']} dio de baja a {v['nombre'].strip()} por {faltas} faltas sin justificar"
            if cancela:
                detalle += f". Postulaciones canceladas: {cancela}"
            hecho = voluntario_modelo.cambiar_estado(id_voluntario, "aprobado", "inactivo", 0, None,
                                                     admin["id_usuario"], "Dar de baja por faltas", detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)
        if not hecho:
            return Respuesta(False, "Ya fue modificado", "Otro administrador cambió a este voluntario hace un momento.")
        mensaje = f"{v['nombre'].strip()} fue dado de baja (ahora está \"inactivo\")."
        if cancela:
            mensaje += f"\nSe cancelaron {cancela} postulaciones a actividades programadas y sus cupos quedaron libres."
        return Respuesta(True, "Listo", mensaje, tipo="info")

    def reiniciar_faltas(self, id_voluntario, motivo):
        #Reactiva al voluntario que sigue activo, sus faltas vigentes se anulan
        #y el conteo vuelve a 0
        #El motivo es obligatorio y se guarda en la reactivación
        if not self._es_admin():
            return self._sin_permiso()
        motivo = " ".join(motivo.split())
        if len(motivo) < 5:
            return Respuesta(False, "Falta el motivo", "Escribe por qué se reactiva al voluntario (mínimo 5 caracteres). "
                                                       "Por ejemplo: \"Hablé con el voluntario y se comprometió a asistir\".")
        if len(motivo) > MOTIVO_MAX:
            return Respuesta(False, "Motivo muy largo", f"Puede tener como máximo {MOTIVO_MAX} caracteres.")
        admin = sesion.obtener()
        try:
            v = modelo.obtener_voluntario(id_voluntario)
            if v is None or v["estado"] != "aprobado":
                return Respuesta(False, "No se puede", "Ese voluntario ya no está aprobado.")
            faltas = modelo.contar_faltas(id_voluntario)
            detalle = f"{admin['usuario']} reactivó a {v['nombre'].strip()} y anuló {faltas} faltas: {motivo}"
            hecho = modelo.reiniciar_faltas(id_voluntario, admin["id_usuario"], motivo, detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)
        if not hecho:
            return Respuesta(False, "Ya fue modificado", "Otro administrador cambió a este voluntario hace un momento.")
        return Respuesta(True, "Listo", f"{v['nombre'].strip()} fue reactivado: sus {faltas} faltas quedaron anuladas (siguen en su historial) y el conteo volvió a 0.", tipo="info")
