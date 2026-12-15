# CONTROLADOR de la pantalla pública "Quiero donar"
from datetime import date

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

from controlador.donacion_reglas import MODALIDADES, MONEDAS, TIPOS, TIPOS_DONANTE, ReglasDonacion
import config
from modelo import donacion_modelo as modelo
from utilidades.respuesta import Respuesta

MAXIMO_PENDIENTES = 3


class DonarControlador:
    TIPOS_DONANTE = list(TIPOS_DONANTE)
    TIPOS = list(TIPOS)
    MONEDAS = MONEDAS
    MODALIDADES = list(MODALIDADES)
    MACRODISTRITOS = config.MACRODISTRITOS

    def __init__(self):
        self.reglas = ReglasDonacion(es_admin=False)

    def abrir_formulario(self):
        try:
            self.reglas.cargar_metodos()
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")
        return Respuesta(True, datos=list(self.reglas.metodos))

    def campos_visibles(self, valores, donante_existe=False):
        return self.reglas.campos_visibles(valores, donante_existe)

    @staticmethod
    def _ocultar(nombre):
        return " ".join(p[0] + "***" for p in str(nombre).split())

    def buscar_donante(self, tipo_donante, ci_nit):
        ci_nit, error = self.reglas.validar("ci_nit", {"tipo_donante": tipo_donante, "ci_nit": ci_nit})
        if error:
            return Respuesta(False, "Revisa el dato", str(error), errores={"ci_nit": str(error)})
        try:
            d = modelo.buscar_donante(ci_nit)
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")
        if d is None:
            return Respuesta(True, datos=None)
        return Respuesta(True, datos=self._ocultar(d["nombre"]))

    def rango_fecha(self, clave):
        return self.reglas.rango_fecha(clave)

    def validar_campo(self, campo, valores, escribiendo=False):
        return self.reglas.validar_campo(campo, valores, escribiendo)

    def donar(self, valores):
        limpios_id, errores = self.reglas.validar_todo(valores, ["tipo_donante", "ci_nit"])
        if errores:
            return Respuesta(False, "Revisa tus datos", "Revisa el campo marcado en rojo.", errores=errores)
        try:
            existente = modelo.buscar_donante(limpios_id["ci_nit"])
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                             tipo="error")

        campos = self.reglas.campos_visibles(valores, donante_existe=existente is not None)
        limpios, errores = self.reglas.validar_todo(valores, campos)
        if errores:
            cantidad = len(errores)
            texto = ("Hay 1 campo con un problema. Revisa el que está marcado en rojo." if cantidad == 1 else
                     f"Hay {cantidad} campos con problemas. Revisa los que están marcados en rojo.")
            return Respuesta(False, "Revisa tus datos", texto, errores=errores)

        donante = {"ci_nit": limpios["ci_nit"]} if existente else self.reglas.datos_donante(limpios)
        donacion = self.reglas.datos_donacion(limpios, date.today().isoformat())
        try:
            resultado, _ = modelo.registrar(donante, donacion, maximo_pendientes=MAXIMO_PENDIENTES)
        except IntegrityError:
            return Respuesta(False, "Intenta de nuevo", "No se pudo guardar. Presiona DONAR otra vez.")
        except ErrorMySQL as error:
            return Respuesta(False, "Error", "No se pudo guardar tu donación. Revisa la conexión a la base de "
                             "datos.\n\nDetalle: " + str(error), tipo="error")
        if resultado == "limite":
            return Respuesta(False, "Tienes donaciones pendientes",
                             f"Ya tienes {MAXIMO_PENDIENTES} donaciones esperando confirmación. "
                             "Cuando el equipo de Manos Unidas las revise podrás registrar otra.")
        return Respuesta(True, "¡Gracias por donar!",
                         "Recibimos tu donación. Un administrador la revisará y se comunicará contigo "
                         "al teléfono o correo que dejaste.", tipo="info")
