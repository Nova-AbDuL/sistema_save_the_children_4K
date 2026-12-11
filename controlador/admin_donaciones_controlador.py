# CONTROLADOR del módulo "Donaciones" del administrador:
# ver las donaciones, registrar una, confirmar o rechazar las pendientes y marcar los recojos.
# Aquí están las reglas; no usa tkinter.
#
# Reglas:
#   - Las donaciones no se editan ni se borran: solo se confirman o se rechazan (con motivo opcional).
#   - Las que registra el administrador entran ya "confirmadas".
#   - Un recojo a domicilio se marca "recogido" o "cancelado" solo si la donación está confirmada.
#   - El administrador puede corregir los datos de un donante, incluido su CI/NIT (no puede repetirse).
#     Sus donaciones anteriores siguen ligadas al mismo donante.
#   - Todo lo que hace el administrador queda en la bitácora.

from datetime import date

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

import config
from controlador.donacion_reglas import MODALIDADES, MONEDAS, TIPOS, TIPOS_DONANTE, ReglasDonacion
from modelo import coordinador_modelo
from modelo import donacion_modelo as modelo
from utilidades import formatos, sesion
from utilidades.respuesta import Respuesta

MOTIVO_MAX = 100

FILTROS = [
    ("pendiente", "Pendientes"),
    ("confirmada", "Confirmadas"),
    ("rechazada", "Rechazadas"),
    (None, "Todas"),
]

NOMBRES_TIPO = {valor: texto for texto, valor in TIPOS.items()}
RECOJO_ABIERTO = ("solicitado", "asignado")      # todavía falta recoger
NOMBRES_MODALIDAD = {valor: texto for texto, valor in MODALIDADES.items()}
NOMBRES_RECOJO = {"solicitado": "Solicitado", "asignado": "Asignado", "recogido": "Recogido", "cancelado": "Cancelado"}


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


def _monto_texto(moneda, monto):
    return f"{moneda} {monto:,.2f}"


class AdminDonacionesControlador:
    TIPOS_DONANTE = list(TIPOS_DONANTE)
    TIPOS = list(TIPOS)
    MONEDAS = MONEDAS
    MODALIDADES = list(MODALIDADES)
    MACRODISTRITOS = config.MACRODISTRITOS

    def __init__(self):
        self.reglas = ReglasDonacion(es_admin=True)

    def filtros(self):
        return FILTROS

    def tipos_filtro(self):
        return self.TIPOS

    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")

    # ---------- Lista ----------
    def datos_lista(self, estado=None, tipo=None, texto=""):
        """tipo: el texto de la lista ("Ropa"...) o None para todos."""
        if not self._es_admin():
            return self._sin_permiso()
        texto = " ".join(texto.split())
        try:
            conteos = modelo.contar_por_estado()
            filas = modelo.listar(estado, TIPOS.get(tipo), texto)
        except ErrorMySQL as error:
            return _error_bd(error)
        conteos["todos"] = sum(conteos.values())
        datos = {
            "conteos": conteos,
            "filas": [{
                "id_donacion": f["id_donacion"],
                "fecha": formatos.fecha_corta(f["fecha"]),
                "donante": f["donante"],
                "tipo": NOMBRES_TIPO[f["tipo"]],
                "detalle": _monto_texto(f["moneda"], f["monto"]) if f["tipo"] == "dinero"
                else f["descripcion_especie"],
                "estado": f["estado"],
            } for f in filas],
        }
        return Respuesta(True, datos=datos)

    # ---------- Detalle ----------
    def datos_detalle(self, id_donacion):
        if not self._es_admin():
            return self._sin_permiso()
        try:
            d = modelo.obtener(id_donacion)
        except ErrorMySQL as error:
            return _error_bd(error)
        if d is None:
            return Respuesta(False, "No encontrada", "Esa donación ya no existe.")

        acciones = []
        if d["estado"] == "pendiente":
            acciones = [("confirmar", "Confirmar", "rojo"), ("rechazar", "Rechazar", "borde")]
        elif d["estado"] == "confirmada" and d["estado_recojo"] in RECOJO_ABIERTO:
            acciones = [("recogido", "Marcar recogido", "rojo"), ("cancelar_recojo", "Cancelar recojo", "borde")]
            if d["modalidad_entrega"] == "recojo_domicilio":
                acciones.insert(1, ("asignar_coordinador", "Asignar coordinador", "borde"))

        filas = [
            ("Donante", d["donante"]),
            ("Tipo de donante", "Empresa" if d["tipo_donante"] == "empresa" else "Persona"),
            ("CI / NIT", d["ci_nit"]),
            ("Teléfono", d["telefono"]),
            ("Correo", d["correo"]),
            ("Donación", NOMBRES_TIPO[d["tipo"]]),
        ]
        if d["tipo"] == "dinero":
            filas += [("Monto", _monto_texto(d["moneda"], d["monto"])), ("Método de pago", d["metodo"]),
                      ("Comprobante", d["nro_comprobante"] or "-")]
        else:
            filas += [("Descripción", d["descripcion_especie"]),
                      ("Entrega", NOMBRES_MODALIDAD[d["modalidad_entrega"]])]
            if d["modalidad_entrega"] == "recojo_domicilio":
                filas += [("Dirección de recojo", d["direccion_recojo"]),
                          ("Macrodistrito", d["macrodistrito_recojo"]),
                          ("Referencia", d["referencia_recojo"] or "-"),
                          ("Fecha de recojo", formatos.fecha_corta(d["fecha_recojo"])),
                          ("Estado del recojo", NOMBRES_RECOJO[d["estado_recojo"]]),
                          ("Coordinador del recojo", (d.get("coordinador_recojo") or "").strip() or "Sin asignar")]
        filas += [("Fecha", formatos.fecha_corta(d["fecha"])),
                  ("Registrada el", formatos.fecha_corta(d["fecha_registro"]))]
        if d["fecha_confirmacion"] is not None:
            quien = "Confirmada" if d["estado"] == "confirmada" else "Rechazada"
            filas.append((quien + " por", f"{d['admin_confirma']} el {formatos.fecha_corta(d['fecha_confirmacion'])}"))
        filas.append(("Mensaje", d["observacion"] or "-"))

        datos = {
            "id_donacion": id_donacion,
            "id_donante": d["id_donante"],
            "titulo": f"Donación de {d['donante']}",
            "donante": d["donante"],
            "estado": d["estado"],
            "filas": filas,
            "acciones": acciones,
        }
        return Respuesta(True, datos=datos)

    # ---------- Confirmar / rechazar ----------
    def _resolver(self, id_donacion, nuevo_estado, motivo):
        if not self._es_admin():
            return self._sin_permiso()
        motivo = " ".join(motivo.split())
        if len(motivo) > MOTIVO_MAX:
            return Respuesta(False, "Texto muy largo", f"El motivo puede tener como máximo {MOTIVO_MAX} caracteres.")
        admin = sesion.obtener()
        try:
            d = modelo.obtener(id_donacion)
            if d is None:
                return Respuesta(False, "No encontrada", "Esa donación ya no existe.")
            if d["estado"] != "pendiente":
                return Respuesta(False, "No se puede", f"Esta donación ya está \"{d['estado']}\".")
            que = _monto_texto(d["moneda"], d["monto"]) if d["tipo"] == "dinero" else d["descripcion_especie"]
            if nuevo_estado == "confirmada":
                accion, verbo = "Confirmar donación", "confirmó"
            else:
                accion, verbo = "Rechazar donación", "rechazó"
            detalle = f"{admin['usuario']} {verbo} la donación de {d['donante']} ({que})"
            if motivo:
                detalle += ". Motivo: " + motivo
            resultado = modelo.resolver(id_donacion, nuevo_estado, admin["id_usuario"], accion, detalle)
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "ya":
            return Respuesta(False, "Ya fue resuelta", "Otro administrador resolvió esta donación hace un momento.")
        return Respuesta(True, "Listo", f"La donación de {d['donante']} ahora está \"{nuevo_estado}\".", tipo="info")

    def confirmar(self, id_donacion):
        return self._resolver(id_donacion, "confirmada", "")

    def rechazar(self, id_donacion, motivo=""):
        return self._resolver(id_donacion, "rechazada", motivo)

    # ---------- Recojo ----------
    def _recojo(self, id_donacion, nuevo_estado):
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        try:
            d = modelo.obtener(id_donacion)
            if d is None:
                return Respuesta(False, "No encontrada", "Esa donación ya no existe.")
            if d["estado"] != "confirmada" or d["estado_recojo"] not in RECOJO_ABIERTO:
                return Respuesta(False, "No se puede", "Esta donación no tiene un recojo abierto.")
            verbo = "marcó como recogida" if nuevo_estado == "recogido" else "canceló el recojo de"
            accion = "Recojo de donación" if nuevo_estado == "recogido" else "Cancelar recojo"
            detalle = f"{admin['usuario']} {verbo} la donación de {d['donante']} ({d['descripcion_especie']})"
            resultado = modelo.marcar_recojo(id_donacion, nuevo_estado, admin["id_usuario"], accion, detalle)
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "ya":
            return Respuesta(False, "Ya cambió", "Otro administrador ya cambió el recojo de esta donación.")
        return Respuesta(True, "Listo", "El recojo quedó como \"" + nuevo_estado + "\".", tipo="info")

    def marcar_recogido(self, id_donacion):
        return self._recojo(id_donacion, "recogido")

    def cancelar_recojo(self, id_donacion):
        return self._recojo(id_donacion, "cancelado")

    def coordinadores_disponibles(self):
        """Coordinadores activos para elegir: [(id, nombre)]."""
        if not self._es_admin():
            return self._sin_permiso()
        try:
            lista = [(c["id_coordinador"], c["nombre"].strip()) for c in coordinador_modelo.listar_activos()]
        except ErrorMySQL as error:
            return _error_bd(error)
        if not lista:
            return Respuesta(False, "Sin coordinadores", "No hay coordinadores activos. "
                             "Crea uno en el módulo Coordinadores.")
        return Respuesta(True, datos=lista)

    def asignar_coordinador(self, id_donacion, id_coordinador):
        """Asigna quién irá a recoger la donación al domicilio (solo recojos abiertos: solicitados o asignados)."""
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        try:
            d = modelo.obtener(id_donacion)
            c = coordinador_modelo.obtener(id_coordinador)
            if d is None or c is None:
                return Respuesta(False, "No encontrado", "La donación o el coordinador ya no existen.")
            if d["modalidad_entrega"] != "recojo_domicilio":
                return Respuesta(False, "No se puede", "Esta donación no es un recojo a domicilio.")
            detalle = (f"{admin['usuario']} asignó a {c['nombre'].strip()} para recoger la donación de "
                       f"{d['donante']} ({d['descripcion_especie']})")
            resultado = modelo.asignar_coordinador_recojo(id_donacion, id_coordinador, admin["id_usuario"],
                                                          detalle[:255])
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "ya":
            return Respuesta(False, "No se puede", "Esta donación ya no tiene un recojo abierto.")
        if resultado == "coordinador":
            return Respuesta(False, "No se puede", "La cuenta de ese coordinador está inactiva.")
        return Respuesta(True, "Listo", f"{c['nombre'].strip()} irá a recoger la donación de {d['donante']}.",
                         tipo="info")

    # ---------- Editar un donante ----------
    CAMPOS_EDITAR = {"persona": ["ci_nit", "nombres", "apellido_paterno", "apellido_materno",
                                 "correo", "telefono", "direccion"],
                     "empresa": ["ci_nit", "razon_social", "correo", "telefono", "direccion"]}

    def datos_donante(self, id_donante):
        """Datos actuales del donante para llenar la ventana de edición."""
        if not self._es_admin():
            return self._sin_permiso()
        try:
            d = modelo.obtener_donante(id_donante)
        except ErrorMySQL as error:
            return _error_bd(error)
        if d is None:
            return Respuesta(False, "No encontrado", "Ese donante ya no existe.")
        campos = self.CAMPOS_EDITAR[d["tipo_donante"]]
        return Respuesta(True, datos={"tipo": "Empresa" if d["tipo_donante"] == "empresa" else "Persona",
                                      "campos": campos,
                                      "valores": {c: d[c] or "" for c in campos}})

    def validar_campo_donante(self, campo, valores, tipo, escribiendo=False):
        return self.reglas.validar_campo(campo, dict(valores, tipo_donante=tipo), escribiendo)

    def editar_donante(self, id_donante, valores):
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()
        try:
            actual = modelo.obtener_donante(id_donante)
            if actual is None:
                return Respuesta(False, "No encontrado", "Ese donante ya no existe.")
            tipo = "Empresa" if actual["tipo_donante"] == "empresa" else "Persona"
            campos = self.CAMPOS_EDITAR[actual["tipo_donante"]]
            limpios, errores = self.reglas.validar_todo(dict(valores, tipo_donante=tipo), campos)
            if errores:
                cantidad = len(errores)
                texto = ("Hay 1 campo con un problema. Revisa el que está marcado en rojo." if cantidad == 1 else
                         f"Hay {cantidad} campos con problemas. Revisa los que están marcados en rojo.")
                return Respuesta(False, "Revisa los datos", texto, errores=errores)
            datos = {c: limpios.get(c) or None for c in
                     ("razon_social", "nombres", "apellido_paterno", "apellido_materno")}
            datos.update({c: limpios[c] for c in ("ci_nit", "correo", "telefono", "direccion")})
            nuevo_nombre = self.reglas.nombre_donante(limpios) if actual["tipo_donante"] == "persona" \
                else limpios["razon_social"]
            detalle = f"{admin['usuario']} corrigió los datos del donante {actual['nombre'].strip()}"
            if limpios["ci_nit"] != actual["ci_nit"]:
                detalle += f". CI/NIT: {actual['ci_nit']} -> {limpios['ci_nit']}"
            resultado = modelo.actualizar_donante(id_donante, datos, admin["id_usuario"], detalle)
        except ErrorMySQL as error:
            return _error_bd(error)
        if resultado == "no_existe":
            return Respuesta(False, "No encontrado", "Ese donante ya no existe.")
        if resultado == "ci_repetido":
            mensaje = "Otro donante ya tiene ese CI/NIT."
            return Respuesta(False, "CI/NIT repetido", mensaje, errores={"ci_nit": mensaje})
        return Respuesta(True, "Listo", f"Los datos de {nuevo_nombre} quedaron guardados.", tipo="info")

    # ---------- Registrar una donación ----------
    def abrir_formulario(self):
        """Carga los métodos de pago. Devuelve los datos para dibujar el formulario."""
        if not self._es_admin():
            return self._sin_permiso()
        try:
            self.reglas.cargar_metodos()
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, datos={"metodos": list(self.reglas.metodos),
                                      "hoy": formatos.hoy_texto()})

    def campos_visibles(self, valores, donante_existe=False):
        return self.reglas.campos_visibles(valores, donante_existe)

    def rango_fecha(self, clave):
        return self.reglas.rango_fecha(clave)

    def validar_campo(self, campo, valores, escribiendo=False):
        return self.reglas.validar_campo(campo, valores, escribiendo)

    def buscar_donante(self, tipo_donante, ci_nit):
        """Busca al donante por su CI/NIT. datos = None si no existe, o un texto para mostrar."""
        if not self._es_admin():
            return self._sin_permiso()
        ci_nit, error = self.reglas.validar("ci_nit", {"tipo_donante": tipo_donante, "ci_nit": ci_nit})
        if error:
            return Respuesta(False, "Revisa el dato", str(error), errores={"ci_nit": str(error)})
        try:
            d = modelo.buscar_donante(ci_nit)
        except ErrorMySQL as error:
            return _error_bd(error)
        if d is None:
            return Respuesta(True, datos=None)
        tipo = "Empresa" if d["tipo_donante"] == "empresa" else "Persona"
        return Respuesta(True, datos=f"{d['nombre']}\n{tipo} · Tel. {d['telefono']}")

    def registrar(self, valores):
        if not self._es_admin():
            return self._sin_permiso()
        admin = sesion.obtener()

        # 1. ¿El donante ya existe? Si existe no se piden ni se cambian sus datos.
        limpios_id, errores = self.reglas.validar_todo(valores, ["tipo_donante", "ci_nit"])
        if errores:
            return self._con_errores(errores)
        try:
            existente = modelo.buscar_donante(limpios_id["ci_nit"])
        except ErrorMySQL as error:
            return _error_bd(error)

        # 2. Revisar todos los campos que se piden
        campos = self.reglas.campos_visibles(valores, donante_existe=existente is not None)
        limpios, errores = self.reglas.validar_todo(valores, campos)
        if errores:
            return self._con_errores(errores)

        # 3. Guardar
        donante = None if existente else self.reglas.datos_donante(limpios)
        donacion = self.reglas.datos_donacion(limpios, date.today().isoformat())
        nombre = existente["nombre"] if existente else self.reglas.nombre_donante(limpios)
        detalle = f"{admin['usuario']} registró una donación de {nombre} ({self.reglas.resumen(limpios)})"
        if existente is None:
            detalle += ". Donante nuevo"
        try:
            if donante is None:
                donante = {"ci_nit": limpios["ci_nit"]}      # el modelo lo busca y lo reutiliza
            resultado, id_donacion = modelo.registrar(donante, donacion, admin["id_usuario"], detalle)
        except IntegrityError:
            return Respuesta(False, "Intenta de nuevo", "Otra persona registró a este donante hace un momento. "
                             "Presiona Buscar otra vez y vuelve a guardar.")
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, "Donación registrada", f"La donación de {nombre} quedó confirmada.", tipo="info",
                         datos=id_donacion)

    @staticmethod
    def _con_errores(errores):
        cantidad = len(errores)
        texto = ("Hay 1 campo con un problema. Revisa el que está marcado en rojo." if cantidad == 1 else
                 f"Hay {cantidad} campos con problemas. Revisa los que están marcados en rojo.")
        return Respuesta(False, "Revisa los datos", texto, errores=errores)

