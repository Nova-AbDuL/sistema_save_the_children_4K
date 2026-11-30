# Controlador del módulo Bitácora del administrador, solo consulta
# Reglas: solo un administrador la ve, las fechas del filtro son opcionales
# y Desde no puede ser después de Hasta

from mysql.connector import Error as ErrorMySQL

import config
from modelo import bitacora_modelo as modelo
from modelo import detalle_modelo
from utilidades import formatos, sesion, validaciones as val
from utilidades.respuesta import Respuesta

MODULOS = {
    "usuario": "Cuentas", "voluntario": "Voluntarios", "documento_usuario": "Documentos", "documento_voluntario": "Documentos",
    "actividad": "Actividades", "postulacion": "Postulaciones", "asistencia": "Asistencia",
    "donacion": "Donaciones", "donante": "Donantes", "reporte": "Reportes",
    "coordinador": "Coordinadores", "lugar": "Actividades",
}
TODOS_USUARIOS = "Todos los usuarios"
TODAS_ACCIONES = "Todas las acciones"


class BitacoraControlador:
    def __init__(self):
        self.usuarios = {}  # texto de la lista a id_usuario

    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede ver la bitácora.")

    def opciones(self):
        #Datos para las listas del filtro, usuarios y acciones
        if not self._es_admin():
            return self._sin_permiso()
        try:
            usuarios = modelo.listar_usuarios()
            acciones = modelo.listar_acciones()
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")
        self.usuarios = {u["usuario"]: u["id_usuario"] for u in usuarios}
        return Respuesta(True, datos={"usuarios": [TODOS_USUARIOS] + list(self.usuarios),
                                      "acciones": [TODAS_ACCIONES] + [a["accion"] for a in acciones]})

    def datos_lista(self, usuario=TODOS_USUARIOS, accion=TODAS_ACCIONES, desde="", hasta="", texto=""):
        if not self._es_admin():
            return self._sin_permiso()
        errores = {}
        desde_iso, error = val.validar_fecha_filtro(desde)
        if error:
            errores["desde"] = str(error)
        hasta_iso, error = val.validar_fecha_filtro(hasta)
        if error:
            errores["hasta"] = str(error)
        if not errores and desde_iso and hasta_iso and desde_iso > hasta_iso:
            errores["desde"] = "\"Desde\" no puede ser después de \"Hasta\"."
        if errores:
            return Respuesta(False, "Revisa las fechas", " ".join(errores.values()), errores=errores)
        try:
            filas = modelo.listar(self.usuarios.get(usuario), None if accion == TODAS_ACCIONES else accion,
                                  desde_iso, hasta_iso, " ".join(texto.split()))
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")
        datos = {
            "filas": [{
                "id": f["id_bitacora"],
                "fecha": formatos.fecha_corta(f["fecha"]) + " " + f["fecha"].strftime("%H:%M"),
                "usuario": f["usuario"],
                "accion": f["accion"],
                "modulo": MODULOS.get(f["tabla_afectada"], f["tabla_afectada"]),
                "detalle": f["detalle"] or "-",
            } for f in filas],
            "limite": modelo.LIMITE,
        }
        datos["aviso"] = (f"Se muestran los {modelo.LIMITE} movimientos más recientes. Usa los filtros para acotar."
                          if len(filas) >= modelo.LIMITE else f"{len(filas)} movimientos")
        return Respuesta(True, datos=datos)

    def cambios(self, id_bitacora):
        #Los campos que cambió un movimiento, vacío si no guardó cambios
        if not self._es_admin():
            return self._sin_permiso()
        try:
            filas = detalle_modelo.listar(id_bitacora)
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")
        vacio = "(vacío)"
        return Respuesta(True, datos=[(f["campo"].capitalize(),
                                       f"{f['valor_anterior'] or vacio} → {f['valor_nuevo'] or vacio}")
                                      for f in filas])
