# CONTROLADOR del registro de voluntarios.
# Revisa cada campo, comprueba que usuario/correo/cédula no estén repetidos
# y manda a guardar. No usa tkinter.

from mysql.connector import Error as ErrorMySQL
from mysql.connector import IntegrityError

from datetime import date

import config
from modelo import usuario_modelo, voluntario_modelo
from utilidades import documentos, seguridad, validaciones as val
from utilidades.respuesta import Respuesta

class RegistroControlador:
    # Orden en que se revisan los campos (y en que se muestran los errores)
    CAMPOS = ["usuario", "correo", "clave", "clave2", "nombres", "apellido_paterno",
              "apellido_materno", "cedula", "extension", "fecha_nacimiento", "genero",
              "telefono", "direccion", "ocupacion", "contacto_emergencia",
              "telefono_emergencia"]

    # Documentos que se piden: (clave, texto, obligatorio). La vista los dibuja con esta lista.
    DOCUMENTOS = documentos.TIPOS

    # Opciones de las listas desplegables (la vista las lee de aquí)
    EXTENSIONES = ["LP", "CB", "SC", "OR", "PT", "CH", "TJ", "BE", "PD"]
    GENEROS = {"Masculino": "M", "Femenino": "F"}

    @staticmethod
    def anios_nacimiento(hoy=None):
        """(año más antiguo, año más reciente) que ofrece la lista de nacimiento: desde 100 años atrás
        hasta quien cumple hoy la edad mínima. Son las mismas reglas de validar_fecha_nacimiento."""
        hoy = hoy or date.today()
        return hoy.year - 100, hoy.year - config.EDAD_MINIMA

    # ---------------------------------------------------------- validación de campos

    def _validar(self, campo, v):
        """Revisa UN campo. v es el diccionario con todo lo que hay escrito.
        Devuelve (valor_limpio, mensaje_de_error)."""
        if campo == "usuario":
            return val.validar_usuario(v["usuario"])
        if campo == "correo":
            return val.validar_correo(v["correo"])
        if campo == "clave":
            return val.validar_contrasena(v["clave"])
        if campo == "clave2":
            return val.validar_repetir_contrasena(v["clave"], v["clave2"])
        if campo == "nombres":
            return val.validar_nombres(v["nombres"])
        if campo == "apellido_paterno":
            return val.validar_apellido_paterno(v["apellido_paterno"])
        if campo == "apellido_materno":
            return val.validar_apellido_materno(v["apellido_materno"])
        if campo == "cedula":
            return val.validar_cedula(v["cedula"])
        if campo == "extension":
            return val.validar_opcion(v["extension"], self.EXTENSIONES, "la extensión de tu cédula")
        if campo == "fecha_nacimiento":
            return val.validar_fecha_nacimiento(v["fecha_nacimiento"])
        if campo == "genero":
            valor, error = val.validar_opcion(v["genero"], list(self.GENEROS), "tu género")
            return self.GENEROS.get(valor, ""), error
        if campo == "telefono":
            return val.validar_telefono(v["telefono"], "tu teléfono")
        if campo == "direccion":
            return val.validar_direccion(v["direccion"])
        if campo == "ocupacion":
            return val.validar_ocupacion(v["ocupacion"])
        if campo == "contacto_emergencia":
            return val.validar_contacto_emergencia(v["contacto_emergencia"])
        if campo == "telefono_emergencia":
            valor, error = val.validar_telefono(v["telefono_emergencia"], "el teléfono de tu contacto de emergencia")
            if error == "":
                propio, error_propio = val.validar_telefono(v["telefono"])
                if error_propio == "" and propio == valor:
                    return valor, "El teléfono de emergencia debe ser distinto al tuyo."
            return valor, error
        return "", ""

    def validar_campo(self, campo, valores, escribiendo=False):
        """Para validar en pantalla. Devuelve el mensaje de error o "" si está bien.
        escribiendo=True: la persona todavía está escribiendo, así que no se avisan
        los errores de "incompleto" (ej. "debe tener 8 dígitos" cuando lleva 3)."""
        error = self._validar(campo, valores)[1]
        if escribiendo and isinstance(error, val.Incompleto):
            return ""
        return error

    def validar_documento(self, tipo, ruta):
        """Revisa el archivo elegido para un documento. Devuelve el error o ""."""
        obligatorio = any(t == tipo and obl for t, _, obl in self.DOCUMENTOS)
        return documentos.revisar(ruta, obligatorio)

    # ---------------------------------------------------------- registrar

    def registrar(self, valores, rutas):
        """valores: los campos escritos. rutas: {tipo_de_documento: ruta del archivo elegido}."""
        # 1. Formato de todos los campos
        limpios = {}
        errores = {}
        for campo in self.CAMPOS:
            limpios[campo], error = self._validar(campo, valores)
            if error:
                errores[campo] = error

        # Los documentos (los errores se marcan con la clave "doc_" + tipo)
        for tipo, _, obligatorio in self.DOCUMENTOS:
            error = documentos.revisar(rutas.get(tipo, ""), obligatorio)
            if error:
                errores["doc_" + tipo] = error

        if errores:
            return self._con_errores(errores)

        # 2. Que usuario, correo y cédula no estén repetidos
        try:
            if usuario_modelo.existe_usuario(limpios["usuario"]):
                errores["usuario"] = "Ese nombre de usuario ya está en uso. Elige otro."
            if usuario_modelo.existe_correo(limpios["correo"]):
                errores["correo"] = "Ya existe una cuenta con ese correo."
            if usuario_modelo.existe_cedula(limpios["cedula"]):
                errores["cedula"] = "Ya existe una persona registrada con esa cédula."
        except ErrorMySQL as error:
            return self._error_conexion(error)

        if errores:
            return self._con_errores(errores)

        # 3. Guardar los archivos en la carpeta privada de la persona y luego los datos en la
        #    base (usuario + voluntario + documentos en una transacción). Si la base falla,
        #    se borra la carpeta para no dejar archivos sueltos.
        datos = dict(limpios)
        datos["contrasena"] = seguridad.encriptar(limpios["clave"])
        datos["id_rol"] = config.ROL_VOLUNTARIO
        datos["estado"] = config.ESTADO_VOL_PENDIENTE
        carpeta = documentos.nombre_carpeta(limpios["cedula"], limpios["apellido_paterno"], limpios["nombres"])
        elegidos = {tipo: rutas[tipo] for tipo, _, _ in self.DOCUMENTOS if rutas.get(tipo)}
        try:
            guardados = documentos.guardar(elegidos, carpeta)
        except OSError as error:
            documentos.borrar_carpeta(carpeta)
            return Respuesta(False, "Error", "No se pudieron guardar tus documentos.\n\nDetalle: " + str(error),
                             tipo="error")
        try:
            voluntario_modelo.registrar(datos, list(guardados.items()))
        except IntegrityError as error:
            documentos.borrar_carpeta(carpeta)
            # Pasa si alguien más registró lo mismo justo en este momento
            return self._con_errores(self._repetido(str(error)))
        except ErrorMySQL as error:
            documentos.borrar_carpeta(carpeta)
            return self._error_conexion(error)

        return Respuesta(True, "Registro enviado",
                         "Tu cuenta fue creada. Un administrador revisará tu solicitud.\n"
                         "Mientras tanto ya puedes iniciar sesión con tu usuario.", tipo="info")

    # ---------------------------------------------------------- ayudas

    def _con_errores(self, errores):
        cantidad = len(errores)
        if cantidad == 1:
            texto = "Hay 1 campo con un problema. Revisa el que está marcado en rojo."
        else:
            texto = f"Hay {cantidad} campos con problemas. Revisa los que están marcados en rojo."
        return Respuesta(False, "Revisa tus datos", texto, errores=errores)

    def _repetido(self, texto_error):
        """Averigua qué dato estaba repetido leyendo el mensaje de MySQL."""
        if "correo" in texto_error:
            return {"correo": "Ya existe una cuenta con ese correo."}
        if "cedula" in texto_error:
            return {"cedula": "Ya existe un voluntario registrado con esa cédula."}
        return {"usuario": "Ese nombre de usuario ya está en uso. Elige otro."}

    def _error_conexion(self, error):
        return Respuesta(False, "Error", "No se pudo guardar. Revisa la conexión a la base de datos.\n\n"
                         "Detalle: " + str(error), tipo="error")
