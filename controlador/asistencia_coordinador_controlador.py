# Controlador de la asistencia para el coordinador

import config
from controlador import asistencia_controlador as base
from modelo import asistencia_modelo as modelo
from utilidades import sesion


class AsistenciaCoordinadorControlador(base.AsistenciaControlador):
    def textos_estado(self):
        return [texto for clave, texto in base.ESTADOS if clave != "justificada"]

    def _autorizado(self):
        usuario = sesion.obtener()
        return (usuario is not None and usuario["id_rol"] == config.ROL_COORDINADOR
                and usuario.get("id_coordinador") is not None)

    def _id_coordinador(self):
        return sesion.obtener()["id_coordinador"]

    def _puede_en(self, id_actividad):
        return modelo.es_coordinador_de(id_actividad, self._id_coordinador())

    def _revisar_permiso_fila(self, fila, fila_bd):
        ya_justificada = fila_bd["estado"] == "justificada"
        if fila["estado"] == base.TEXTO_DE["justificada"]:
            # Si ya estaba justificada el coordinador no la toca
            return "omitir" if ya_justificada else "Solo un administrador puede marcar una falta como justificada."
        if ya_justificada:
            return "Esta falta la justificó un administrador. No se puede cambiar."
        return ""

    def _aviso_limite(self, llegaron):
        return ("Atención: llegaron al límite de " + str(config.FALTAS_LIMITE) + " faltas sin justificar:\n- "
                + "\n- ".join(llegaron) + "\nUn administrador decidirá qué hacer.")

    # Lo siguiente es solo del administrador
    def datos_avisos(self):
        from utilidades.respuesta import Respuesta
        return Respuesta(True, datos={"limite": config.FALTAS_LIMITE, "filas": []})

    def dar_de_baja(self, id_voluntario):
        return self._sin_permiso()

    def reiniciar_faltas(self, id_voluntario, motivo):
        return self._sin_permiso()
