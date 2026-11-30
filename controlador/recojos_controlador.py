# Controlador de los recojos del coordinador
# Son las donaciones en especie confirmadas que debe recoger en el domicilio del donante

from mysql.connector import Error as ErrorMySQL

import config
from modelo import donacion_modelo as modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

FILTROS = [("asignado", "Por recoger"), ("recogido", "Recogidos"), ("cancelado", "No recogidos")]
MOTIVO_MIN = 5
MOTIVO_MAX = 100


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


class RecojosControlador:
    def filtros(self):
        return FILTROS

    @staticmethod
    def _id_coordinador():
        usuario = sesion.obtener()
        if usuario is None or usuario["id_rol"] != config.ROL_COORDINADOR:
            return None
        return usuario.get("id_coordinador")

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un coordinador puede ver sus recojos.")

    # lista
    def datos_lista(self, estado="asignado"):
        id_coordinador = self._id_coordinador()
        if id_coordinador is None:
            return self._sin_permiso()
        try:
            conteos = modelo.contar_recojos(id_coordinador)
            filas = modelo.listar_recojos(id_coordinador, estado)
        except ErrorMySQL as error:
            return _error_bd(error)
        datos = {
            "conteos": conteos,
            "filas": [{
                "id_donacion": f["id_donacion"],
                "fecha": formatos.fecha_corta(f["fecha_recojo"]),
                "donante": f["donante"].strip(),
                "direccion": f["direccion_recojo"],
                "que": f["descripcion_especie"],
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    # detalle
    def datos_detalle(self, id_donacion):
        id_coordinador = self._id_coordinador()
        if id_coordinador is None:
            return self._sin_permiso()
        try:
            d = modelo.obtener(id_donacion)
        except ErrorMySQL as error:
            return _error_bd(error)
        if d is None or d["id_coordinador_recojo"] != id_coordinador:
            return Respuesta(False, "No encontrado", "Ese recojo no está asignado a ti.")
        acciones = []
        if d["estado_recojo"] == "asignado":
            acciones = [("recogido", "Marcar recogido", "rojo"), ("no_recogido", "No se pudo recoger", "borde")]
        filas = [
            ("Donante", d["donante"].strip()),
            ("Teléfono", d["telefono"]),
            ("Qué recoger", d["descripcion_especie"]),
            ("Dirección", d["direccion_recojo"]),
            ("Macrodistrito", d["macrodistrito_recojo"]),
            ("Referencia", d["referencia_recojo"] or "-"),
            ("Fecha de recojo", formatos.fecha_corta(d["fecha_recojo"])),
            ("Mensaje del donante", d["observacion"] or "-"),
        ]
        datos = {"id_donacion": id_donacion, "titulo": f"Recojo de {d['donante'].strip()}",
                 "estado": d["estado_recojo"], "filas": filas, "acciones": acciones}
        return Respuesta(True, datos=datos)

    # marcar
    def _marcar(self, id_donacion, nuevo_estado, motivo=""):
        id_coordinador = self._id_coordinador()
        if id_coordinador is None:
            return self._sin_permiso()
        usuario = sesion.obtener()
        try:
            d = modelo.obtener(id_donacion)
            if d is None or d["id_coordinador_recojo"] != id_coordinador:
                return Respuesta(False, "No encontrado", "Ese recojo no está asignado a ti.")
            if d["estado"] != "confirmada" or d["estado_recojo"] != "asignado":
                return Respuesta(False, "No se puede", "Este recojo ya no está por recoger.")
            donante = d["donante"].strip()
            if nuevo_estado == "recogido":
                accion = "Recojo de donación"
                detalle = f"{usuario['usuario']} (coordinador) recogió la donación de {donante} ({d['descripcion_especie']})"
            else:
                accion = "Recojo no realizado"
                detalle = (f"{usuario['usuario']} (coordinador) no pudo recoger la donación de {donante} "
                           f"({d['descripcion_especie']}). Motivo: {motivo}")
            resultado = modelo.marcar_recojo(id_donacion, nuevo_estado, usuario["id_usuario"], accion,
                                             detalle[:255], id_coordinador)
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "ya":
            return Respuesta(False, "Ya cambió", "Este recojo ya no está por recoger o ya no es tuyo.")
        if nuevo_estado == "recogido":
            return Respuesta(True, "Listo", f"Quedó registrado el recojo de {donante}.", tipo="info")
        return Respuesta(True, "Listo", "Quedó registrado que no se pudo recoger. El administrador lo verá "
                         "en Donaciones.", tipo="info")

    def marcar_recogido(self, id_donacion):
        return self._marcar(id_donacion, "recogido")

    def no_se_pudo(self, id_donacion, motivo):
        motivo = " ".join(motivo.split())
        if len(motivo) < MOTIVO_MIN:
            return Respuesta(False, "Falta el motivo", f"Escribe por qué no se pudo recoger (mínimo {MOTIVO_MIN} "
                             "caracteres). Por ejemplo: \"No había nadie en la casa\".")
        if len(motivo) > MOTIVO_MAX:
            return Respuesta(False, "Motivo muy largo", f"Puede tener como máximo {MOTIVO_MAX} caracteres.")
        return self._marcar(id_donacion, "cancelado", motivo)
