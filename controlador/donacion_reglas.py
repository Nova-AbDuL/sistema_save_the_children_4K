# REGLAS de los formularios de donación. Las usan los dos controladores:
#   AdminDonacionesControlador (el administrador registra una donación)
#   DonarControlador           (la pantalla pública "Quiero donar")
# Decide qué campos se piden según lo que se elija, revisa cada uno y arma los datos
# para el modelo. No usa tkinter ni SQL (solo pide la lista de métodos de pago al modelo).

from datetime import date, timedelta

import config
from modelo import donacion_modelo
from utilidades import validaciones as val

TIPOS_DONANTE = {"Persona": "persona", "Empresa": "empresa"}
TIPOS = {"Dinero": "dinero", "Ropa": "ropa", "Alimentos": "alimentos", "Insumos": "insumos", "Otro": "otro"}
MONEDAS = ["BOB", "USD"]
MODALIDADES = {"Entrega en la oficina": "oficina", "Recojo a domicilio": "recojo_domicilio"}

CAMPOS_DONANTE = ["razon_social", "nombres", "apellido_paterno", "apellido_materno",
                  "correo", "telefono", "direccion"]


class ReglasDonacion:
    def __init__(self, es_admin):
        """es_admin=True: se pide la fecha de la donación y se ven todos los métodos de pago.
        es_admin=False (pantalla pública): la fecha es hoy y solo se ven los métodos activos."""
        self.es_admin = es_admin
        self.metodos = {}       # nombre -> (id_metodo_pago, requiere_comprobante)

    def cargar_metodos(self):
        filas = donacion_modelo.listar_metodos(solo_activos=not self.es_admin)
        self.metodos = {f["nombre"]: (f["id_metodo_pago"], bool(f["requiere_comprobante"])) for f in filas}

    # ---------------------------------------------------------- qué fechas se pueden elegir

    @staticmethod
    def rango_fecha(clave, hoy=None):
        """(primer día, último día) que se puede elegir en el calendario de ese campo.
        Son las mismas reglas de validar_fecha_donacion (hasta hoy, 1 año atrás)
        y validar_fecha_recojo (desde hoy, hasta 90 días)."""
        hoy = hoy or date.today()
        if clave == "fecha_recojo":
            return hoy, hoy + timedelta(days=90)
        return hoy - timedelta(days=365), hoy

    # ---------------------------------------------------------- qué campos se piden

    def campos_visibles(self, v, donante_existe=False):
        """Lista (en orden) de los campos que hay que mostrar con lo que hay escrito en v.
        donante_existe=True: ya se encontró al donante, así que no se piden sus datos."""
        campos = ["tipo_donante", "ci_nit"]
        if not donante_existe:
            if v.get("tipo_donante") == "Empresa":
                campos.append("razon_social")
            else:
                campos += ["nombres", "apellido_paterno", "apellido_materno"]
            campos += ["correo", "telefono", "direccion"]
        campos.append("tipo")
        if v.get("tipo") == "Dinero":
            campos += ["metodo", "moneda", "monto"]
            if self.metodos.get(v.get("metodo"), (0, False))[1]:
                campos.append("comprobante")
        elif v.get("tipo") in TIPOS:
            campos += ["descripcion", "modalidad"]
            if v.get("modalidad") == "Recojo a domicilio":
                campos += ["direccion_recojo", "macrodistrito_recojo", "referencia_recojo", "fecha_recojo"]
        if self.es_admin:
            campos.append("fecha")
        campos.append("observacion")
        return campos

    # ---------------------------------------------------------- revisar un campo

    def validar(self, campo, v):
        """Devuelve (valor_limpio, mensaje_de_error)."""
        if campo == "tipo_donante":
            valor, error = val.validar_opcion(v.get("tipo_donante", ""), list(TIPOS_DONANTE), "el tipo de donante")
            return TIPOS_DONANTE.get(valor, ""), error
        if campo == "ci_nit":
            return val.validar_ci_nit(v.get("ci_nit", ""), TIPOS_DONANTE.get(v.get("tipo_donante", ""), ""))
        if campo == "razon_social":
            return val.validar_razon_social(v["razon_social"])
        if campo == "nombres":
            return val.validar_letras(v["nombres"], "los nombres", "Los nombres", True, 2, 60)
        if campo == "apellido_paterno":
            return val.validar_letras(v["apellido_paterno"], "el apellido paterno", "El apellido paterno",
                                      False, 2, 40)
        if campo == "apellido_materno":
            return val.validar_apellido_materno_opcional(v["apellido_materno"])
        if campo == "correo":
            return val.validar_correo(v["correo"])
        if campo == "telefono":
            return val.validar_telefono_donante(v["telefono"])
        if campo == "direccion":
            return val.validar_direccion(v["direccion"], "la dirección")
        if campo == "tipo":
            valor, error = val.validar_opcion(v.get("tipo", ""), list(TIPOS), "qué vas a donar")
            return TIPOS.get(valor, ""), error
        if campo == "metodo":
            valor, error = val.validar_opcion(v.get("metodo", ""), list(self.metodos), "el método de pago")
            return self.metodos.get(valor, (None, False))[0], error
        if campo == "moneda":
            return val.validar_opcion(v.get("moneda", ""), MONEDAS, "la moneda")
        if campo == "monto":
            return val.validar_monto(v["monto"])
        if campo == "comprobante":
            return val.validar_comprobante(v["comprobante"])
        if campo == "descripcion":
            return val.validar_descripcion_especie(v["descripcion"])
        if campo == "modalidad":
            valor, error = val.validar_opcion(v.get("modalidad", ""), list(MODALIDADES), "cómo entregarás la donación")
            return MODALIDADES.get(valor, ""), error
        if campo == "direccion_recojo":
            return val.validar_direccion(v["direccion_recojo"], "la dirección donde se recogerá")
        if campo == "macrodistrito_recojo":
            return val.validar_opcion(v.get("macrodistrito_recojo", ""), config.MACRODISTRITOS, "el macrodistrito")
        if campo == "referencia_recojo":
            return val.validar_referencia(v["referencia_recojo"])
        if campo == "fecha_recojo":
            return val.validar_fecha_recojo(v["fecha_recojo"])
        if campo == "fecha":
            return val.validar_fecha_donacion(v["fecha"])
        if campo == "observacion":
            return val.validar_observacion_donacion(v["observacion"])
        return "", ""

    def validar_campo(self, campo, valores, escribiendo=False):
        """Para validar en pantalla: devuelve el mensaje de error o "".
        escribiendo=True: no se avisan los errores "incompleto" mientras la persona escribe."""
        error = self.validar(campo, valores)[1]
        if escribiendo and isinstance(error, val.Incompleto):
            return ""
        return str(error)

    def validar_todo(self, valores, campos):
        """Revisa todos los campos de la lista. Devuelve (limpios, errores)."""
        limpios, errores = {}, {}
        for campo in campos:
            limpios[campo], error = self.validar(campo, valores)
            if error:
                errores[campo] = str(error)
        return limpios, errores

    # ---------------------------------------------------------- armar los datos para el modelo

    @staticmethod
    def datos_donante(limpios):
        return {
            "tipo_donante": limpios["tipo_donante"], "ci_nit": limpios["ci_nit"],
            "razon_social": limpios.get("razon_social") or None,
            "nombres": limpios.get("nombres") or None,
            "apellido_paterno": limpios.get("apellido_paterno") or None,
            "apellido_materno": limpios.get("apellido_materno") or None,
            "correo": limpios["correo"], "telefono": limpios["telefono"],
            "direccion": limpios["direccion"],
        }

    @staticmethod
    def nombre_donante(limpios):
        if limpios.get("razon_social"):
            return limpios["razon_social"]
        return " ".join(x for x in (limpios["nombres"], limpios["apellido_paterno"],
                                    limpios.get("apellido_materno")) if x)

    @staticmethod
    def datos_donacion(limpios, fecha_hoy):
        es_dinero = limpios["tipo"] == "dinero"
        recojo = not es_dinero and limpios["modalidad"] == "recojo_domicilio"
        return {
            "tipo": limpios["tipo"],
            "id_metodo_pago": limpios.get("metodo") if es_dinero else None,
            "monto": limpios.get("monto") if es_dinero else None,
            "moneda": limpios.get("moneda") if es_dinero else None,
            "descripcion_especie": None if es_dinero else limpios["descripcion"],
            "modalidad_entrega": None if es_dinero else limpios["modalidad"],
            "direccion_recojo": limpios["direccion_recojo"] if recojo else None,
            "macrodistrito_recojo": limpios["macrodistrito_recojo"] if recojo else None,
            "referencia_recojo": (limpios["referencia_recojo"] or None) if recojo else None,
            "latitud_recojo": None,      # reservadas para el mapa (todavía no se piden)
            "longitud_recojo": None,
            "fecha_recojo": limpios["fecha_recojo"] if recojo else None,
            "estado_recojo": "solicitado" if recojo else None,
            "nro_comprobante": limpios.get("comprobante") or None,
            "fecha": limpios.get("fecha", fecha_hoy),
            "observacion": limpios.get("observacion") or None,
        }

    @staticmethod
    def resumen(limpios):
        """Texto corto de la donación para la bitácora: "Bs 150.00 (QR)" o "ropa: 20 frazadas"."""
        if limpios["tipo"] == "dinero":
            return f"{limpios['moneda']} {limpios['monto']}"
        return f"{limpios['tipo']}: {limpios['descripcion']}"
