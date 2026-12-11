# FORMULARIO de donación (solo dibuja). Lo usan dos pantallas:
#   - VentanaDonacion (el administrador registra una donación)
#   - DonarVista      (la pantalla pública "Quiero donar")
# Muestra solo los campos que el controlador dice que hay que pedir (por ejemplo, el método de
# pago solo si se dona dinero). No valida nada por su cuenta: le pregunta al controlador.

import tkinter as tk

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import CampoFecha, CampoLinea, CampoLista, mostrar_respuesta


def _opciones(controlador, metodos):
    return {
        "tipo_donante": controlador.TIPOS_DONANTE, "tipo": controlador.TIPOS, "metodo": metodos,
        "moneda": controlador.MONEDAS, "modalidad": controlador.MODALIDADES,
        "macrodistrito_recojo": controlador.MACRODISTRITOS,
    }


# (clave, título, ¿es lista?)
CAMPOS_DONANTE = [
    ("tipo_donante", "TIPO DE DONANTE", True), ("ci_nit", "CÉDULA DE IDENTIDAD O NIT", False),
    ("razon_social", "NOMBRE DE LA EMPRESA", False), ("nombres", "NOMBRES", False),
    ("apellido_paterno", "APELLIDO PATERNO", False), ("apellido_materno", "APELLIDO MATERNO (OPCIONAL)", False),
    ("correo", "CORREO ELECTRÓNICO", False), ("telefono", "TELÉFONO", False),
    ("direccion", "DIRECCIÓN", False),
]
CAMPOS_DONACION = [
    ("tipo", "¿QUÉ VAS A DONAR?", True), ("metodo", "MÉTODO DE PAGO", True), ("moneda", "MONEDA", True),
    ("monto", "MONTO", False), ("comprobante", "NÚMERO DE COMPROBANTE", False),
    ("descripcion", "DESCRIBE LA DONACIÓN (EJ: 20 FRAZADAS NUEVAS)", False),
    ("modalidad", "¿CÓMO LA ENTREGARÁS?", True),
    ("direccion_recojo", "DIRECCIÓN DONDE LA RECOGEMOS", False),
    ("macrodistrito_recojo", "MACRODISTRITO (LA PAZ)", True),
    ("referencia_recojo", "REFERENCIA (OPCIONAL, EJ: PORTÓN VERDE)", False),
    ("fecha_recojo", "FECHA DE RECOJO", False),
    ("fecha", "FECHA DE LA DONACIÓN", False),
    ("observacion", "MENSAJE (OPCIONAL)", False),
]
FECHAS = ("fecha", "fecha_recojo")


class FormularioDonacion(tk.Frame):
    def __init__(self, padre, controlador, metodos, buscador=None, fecha_hoy="",
                 texto_boton="Buscar donante", texto_existe="Donante encontrado:",
                 texto_nuevo="No existe. Completa sus datos para crearlo."):
        """controlador: AdminDonacionesControlador o DonarControlador.
        metodos: nombres de los métodos de pago.
        buscador: función(tipo_donante, ci_nit) -> Respuesta. Si se pasa, el formulario pide primero
                  buscar al donante por su CI/NIT (así lo usa el administrador)."""
        super().__init__(padre, bg=config.BLANCO)
        self.controlador = controlador
        self.buscador = buscador
        self.texto_boton = texto_boton       # el administrador ve "Buscar donante"; el público "Continuar"
        self.texto_existe = texto_existe
        self.texto_nuevo = texto_nuevo
        self.estado_busqueda = None      # None (sin buscar), "existe" o "nuevo"
        self.campos = {}                 # clave -> CampoLinea o CampoLista
        self.listas = _opciones(controlador, metodos)

        self.titulo_donante = self._titulo("DATOS DEL DONANTE")
        self.zona_donante = tk.Frame(self, bg=config.BLANCO)
        self.zona_donante.pack(fill="x")
        for clave, titulo, es_lista in CAMPOS_DONANTE:
            self._crear(self.zona_donante, clave, titulo, es_lista)
            if clave == "ci_nit" and buscador is not None:
                self._armar_busqueda()
        self.titulo_donacion = self._titulo("DATOS DE LA DONACIÓN")
        self.zona_donacion = tk.Frame(self, bg=config.BLANCO)
        self.zona_donacion.pack(fill="x")
        for clave, titulo, es_lista in CAMPOS_DONACION:
            self._crear(self.zona_donacion, clave, titulo, es_lista)

        self.campos["tipo_donante"].lista.set("Persona")
        self.campos["moneda"].lista.set("BOB")
        if fecha_hoy:
            self.campos["fecha"].poner(fecha_hoy)
        self.actualizar()

    # ---------------------------------------------------------- dibujo

    def _titulo(self, texto):
        marco = tk.Frame(self, bg=config.BLANCO)
        marco.pack(fill="x", pady=(18, 0))
        tk.Label(marco, text=texto, font=tema.f(10, "bold"), fg=config.ROJO, bg=config.BLANCO,
                 anchor="w").pack(fill="x")
        tk.Frame(marco, height=1, bg=config.GRIS_CLARO).pack(fill="x", pady=(4, 0))
        return marco

    def _crear(self, padre, clave, titulo, es_lista):
        if clave in FECHAS:
            # Calendario: no se escribe y no deja elegir días fuera del rango que dice el controlador
            minimo, maximo = self.controlador.rango_fecha(clave)
            campo = CampoFecha(padre, titulo, minimo, maximo, margen=None)
            campo.enlazar("<<ComboboxSelected>>", lambda e, c=clave: self._revisar(c))
        elif es_lista:
            campo = CampoLista(padre, titulo, self.listas[clave], margen=None)
            campo.enlazar("<<ComboboxSelected>>", lambda e, c=clave: self._al_elegir(c))
        else:
            campo = CampoLinea(padre, titulo, margen=None)
            campo.enlazar("<KeyRelease>", lambda e, c=clave: self._al_escribir(c))
            campo.enlazar("<FocusOut>", lambda e, c=clave: self._revisar(c))
        self.campos[clave] = campo

    def _armar_busqueda(self):
        """Botón Buscar y el cuadro que muestra al donante encontrado (solo para el administrador)."""
        self.fila_busqueda = tk.Frame(self.zona_donante, bg=config.BLANCO)
        self.boton_buscar = boton_pequeno(self.fila_busqueda, self.texto_boton, self._buscar)
        self.boton_buscar.pack(side="left", pady=(8, 0))
        self.aviso_busqueda = tk.Label(self.fila_busqueda, text="", font=tema.f(9), fg=config.GRIS, bg=config.BLANCO,
                                       justify="left", anchor="w", wraplength=330)
        self.aviso_busqueda.pack(side="left", padx=(14, 0), pady=(8, 0))
        self.campos["ci_nit"].enlazar("<Return>", lambda e: self._buscar())

    # ---------------------------------------------------------- mostrar u ocultar campos

    def valores(self):
        return {clave: campo.get() for clave, campo in self.campos.items()}

    def donante_existe(self):
        return self.estado_busqueda == "existe"

    def _visibles(self):
        v = self.valores()
        if self.buscador is not None and self.estado_busqueda is None:
            return ["tipo_donante", "ci_nit"]          # primero hay que buscar
        return self.controlador.campos_visibles(v, self.donante_existe()) if self.buscador is not None \
            else self.controlador.campos_visibles(v)

    def actualizar(self):
        """Muestra solo los campos que corresponden, en su orden."""
        visibles = self._visibles()
        for clave, campo in self.campos.items():
            campo.pack_forget()
        if self.buscador is not None:
            self.fila_busqueda.pack_forget()
        for zona, lista in ((self.zona_donante, CAMPOS_DONANTE), (self.zona_donacion, CAMPOS_DONACION)):
            for clave, _, _ in lista:
                if clave in visibles:
                    self.campos[clave].pack(fill="x", in_=zona)
                    if clave == "ci_nit" and self.buscador is not None:
                        self.fila_busqueda.pack(fill="x", in_=zona)
        # La zona de la donación aparece solo cuando ya se pueden pedir sus campos
        if "tipo" in visibles:
            self.titulo_donacion.pack(fill="x", pady=(18, 0), before=self.zona_donacion)
        else:
            self.titulo_donacion.pack_forget()

    # ---------------------------------------------------------- revisar mientras escriben

    def _al_elegir(self, clave):
        if clave == "tipo_donante":
            self._reiniciar_busqueda()
            self._revisar("ci_nit")
        self.actualizar()
        self._revisar(clave)

    def _al_escribir(self, clave):
        if clave == "ci_nit":
            self._reiniciar_busqueda()
            self.actualizar()
        if clave == "metodo":
            self.actualizar()
        self._revisar(clave, escribiendo=True)

    def _revisar(self, clave, escribiendo=False):
        campo = self.campos[clave]
        if campo.get().strip() == "":
            campo.sin_error()
            return
        mensaje = self.controlador.validar_campo(clave, self.valores(), escribiendo)
        if mensaje:
            campo.error(mensaje)
        else:
            campo.sin_error()

    # ---------------------------------------------------------- búsqueda del donante (administrador)

    def _reiniciar_busqueda(self):
        if self.buscador is not None and self.estado_busqueda is not None:
            self.estado_busqueda = None
            self.aviso_busqueda.config(text="")

    def _buscar(self):
        v = self.valores()
        respuesta = self.buscador(v["tipo_donante"], v["ci_nit"])
        if not respuesta.ok:
            if "ci_nit" in respuesta.errores:
                self.campos["ci_nit"].error(respuesta.errores["ci_nit"])
            else:
                mostrar_respuesta(respuesta, self)
            return
        self.campos["ci_nit"].sin_error()
        if respuesta.datos is None:
            self.estado_busqueda = "nuevo"
            self.aviso_busqueda.config(text=self.texto_nuevo, fg=config.GRIS)
        else:
            self.estado_busqueda = "existe"
            self.aviso_busqueda.config(text=self.texto_existe + "\n" + respuesta.datos, fg="#1F7A44")
        self.actualizar()

    # ---------------------------------------------------------- errores del guardado

    def mostrar_errores(self, errores):
        for campo in self.campos.values():
            campo.sin_error()
        for clave, mensaje in errores.items():
            if clave in self.campos:
                self.campos[clave].error(mensaje)

    def primer_error(self, errores):
        """El primer campo con error, en el orden en que se ven en pantalla."""
        for clave, _, _ in CAMPOS_DONANTE + CAMPOS_DONACION:
            if clave in errores:
                return self.campos[clave]
        return None
