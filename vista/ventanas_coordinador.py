# Ventanas del módulo de coordinadores, las usa el administrador
# VentanaCoordinador crea la cuenta de un coordinador
# VentanaElegir elige uno de una lista para asignarlo a una actividad o recojo
# Solo dibujan, las reglas están en los controladores

import tkinter as tk

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import AreaDesplazable, CampoArchivo, CampoLinea, CampoLista, mostrar_respuesta
from vista.ventanas_voluntario import VentanaBase


class VentanaCoordinador(VentanaBase):
    # (campo, título, oculto)
    CAMPOS = [
        ("cedula", "Cédula de identidad", False),
        ("nombres", "Nombres", False),
        ("apellido_paterno", "Apellido paterno", False),
        ("apellido_materno", "Apellido materno (opcional)", False),
        ("telefono", "Teléfono", False),
        ("correo", "Correo electrónico", False),
        ("usuario", "Nombre de usuario", False),
        ("clave", "Contraseña inicial", True),
        ("clave2", "Repite la contraseña", True),
    ]

    def __init__(self, padre, controlador, al_terminar):
        super().__init__(padre, "Nuevo coordinador", 480, 700)
        self.controlador = controlador
        self.al_terminar = al_terminar

        tk.Label(self, text="Nuevo coordinador", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(20, 0))
        tk.Label(self, text="Tú creas la cuenta y le entregas el usuario y la contraseña inicial.",
                 font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", padx=28)

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(side="bottom", fill="x", padx=28, pady=14)
        boton_pequeno(botones, "Crear cuenta", self._guardar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

        self.area = AreaDesplazable(self, ancho_maximo=420)
        self.area.pack(fill="both", expand=True, padx=(10, 0))
        self.campos = {}
        for campo, titulo, oculto in self.CAMPOS:
            self.campos[campo] = CampoLinea(self.area.contenido, titulo, oculto=oculto, margen=18)
            self.campos[campo].enlazar("<FocusOut>", lambda e, c=campo: self._revisar(c))
            if campo == "cedula":
                self.campos["extension"] = CampoLista(self.area.contenido, "Extensión de la cédula",
                                                      self.controlador.EXTENSIONES, margen=18)
        # Un selector de archivo por cada documento, los obligatorios llevan * en el título
        self.archivos = {}
        for tipo, texto, obligatorio in self.controlador.DOCUMENTOS:
            titulo = texto + ("" if obligatorio else " (opcional)")
            self.archivos[tipo] = CampoArchivo(self.area.contenido, titulo,
                                               lambda ruta, t=tipo: self._revisar_documento(t, ruta), margen=18)

    def _valores(self):
        return {campo: self.campos[campo].get() for campo in self.campos}

    def _revisar_documento(self, tipo, ruta):
        error = self.controlador.validar_documento(tipo, ruta)
        if error:
            self.archivos[tipo].error(error)
        else:
            self.archivos[tipo].sin_error()

    def _revisar(self, campo):
        """Al salir de un campo con algo escrito se muestra su error si lo hay"""
        if self.campos[campo].get().strip() == "":
            return
        error = self.controlador.validar_campo(campo, self._valores())
        if error:
            self.campos[campo].error(error)
        else:
            self.campos[campo].sin_error()

    def _guardar(self):
        rutas = {tipo: campo.ruta for tipo, campo in self.archivos.items()}
        respuesta = self.controlador.crear(self._valores(), rutas)
        for campo in list(self.campos.values()) + list(self.archivos.values()):
            campo.sin_error()
        for campo, mensaje in respuesta.errores.items():
            if campo.startswith("doc_"):
                self.archivos[campo[4:]].error(mensaje)
            else:
                self.campos[campo].error(mensaje)
        if not respuesta.ok:
            if not respuesta.errores:
                mostrar_respuesta(respuesta, self)
            else:
                primero = next((c for c in self.campos if c in respuesta.errores), None)
                if primero:
                    self.campos[primero].enfocar()
            return
        mostrar_respuesta(respuesta, self)
        self.destroy()
        self.al_terminar()


class VentanaElegir(VentanaBase):
    """Lista desplegable con opciones (id, texto), enviar(id) devuelve una Respuesta"""

    def __init__(self, padre, titulo, encabezado, opciones, enviar, al_terminar, boton="Asignar", etiqueta="Coordinador"):
        super().__init__(padre, titulo, 460, 260)
        self.opciones = {texto: clave for clave, texto in opciones}
        self.enviar = enviar
        self.al_terminar = al_terminar

        tk.Label(self, text=encabezado, font=tema.f(12, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=400, justify="left").pack(anchor="w", padx=28, pady=(22, 0))
        self.etiqueta = etiqueta
        self.campo = CampoLista(self, etiqueta, list(self.opciones), margen=28)

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(side="bottom", fill="x", padx=28, pady=18)
        boton_pequeno(botones, boton, self._enviar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

    def _enviar(self):
        elegido = self.campo.get()
        if elegido == "":
            self.campo.error(f"Elige un valor de la lista ({self.etiqueta.lower()}).")
            return
        respuesta = self.enviar(self.opciones[elegido])
        mostrar_respuesta(respuesta, self)
        if respuesta.ok:
            self.destroy()
            self.al_terminar()
