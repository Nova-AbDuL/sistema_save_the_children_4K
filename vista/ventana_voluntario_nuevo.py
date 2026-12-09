# Ventana "Nuevo voluntario" (la usa el administrador). Solo dibuja: las reglas están en
# AdminVoluntarioNuevoControlador.

import tkinter as tk

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import AreaDesplazable, CampoArchivo, CampoFechaLista, CampoLinea, CampoLista, mostrar_respuesta
from vista.ventanas_voluntario import VentanaBase


class VentanaVoluntarioNuevo(VentanaBase):
    # (campo, título, oculto)
    CAMPOS = [
        ("cedula", "Cédula de identidad", False),
        ("nombres", "Nombres", False),
        ("apellido_paterno", "Apellido paterno", False),
        ("apellido_materno", "Apellido materno (opcional)", False),
        ("fecha_nacimiento", "Fecha de nacimiento", False),
        ("genero", "Género", False),
        ("telefono", "Teléfono", False),
        ("correo", "Correo electrónico", False),
        ("direccion", "Dirección", False),
        ("ocupacion", "Ocupación", False),
        ("contacto_emergencia", "Contacto de emergencia", False),
        ("telefono_emergencia", "Teléfono de emergencia", False),
        ("usuario", "Nombre de usuario", False),
        ("clave", "Contraseña inicial", True),
        ("clave2", "Repite la contraseña", True),
    ]

    def __init__(self, padre, controlador, al_terminar):
        super().__init__(padre, "Nuevo voluntario", 480, 700)
        self.controlador = controlador
        self.al_terminar = al_terminar

        tk.Label(self, text="Nuevo voluntario", font=tema.f(14, "bold"), fg=config.NEGRO,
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
            if campo == "genero":
                self.campos[campo] = CampoLista(self.area.contenido, titulo, list(self.controlador.GENEROS),
                                                margen=18)
            elif campo == "fecha_nacimiento":
                anio_min, anio_max = self.controlador.anios_nacimiento()
                self.campos[campo] = CampoFechaLista(self.area.contenido, titulo, anio_min, anio_max, margen=18)
                self.campos[campo].enlazar("<<ComboboxSelected>>", lambda e: self._revisar("fecha_nacimiento"))
            else:
                self.campos[campo] = CampoLinea(self.area.contenido, titulo, oculto=oculto, margen=18)
                self.campos[campo].enlazar("<FocusOut>", lambda e, c=campo: self._revisar(c))
            if campo == "cedula":
                self.campos["extension"] = CampoLista(self.area.contenido, "Extensión de la cédula",
                                                      self.controlador.EXTENSIONES, margen=18)

        # Documentos: todos opcionales
        self.archivos = {}
        for tipo, texto, _ in self.controlador.DOCUMENTOS:
            self.archivos[tipo] = CampoArchivo(self.area.contenido, texto + " (opcional)",
                                               lambda ruta, t=tipo: self._revisar_documento(t, ruta), margen=18)

        # Por defecto la cuenta queda aprobada
        self.aprobado = tk.BooleanVar(value=True)
        tk.Checkbutton(self.area.contenido, text="Crear la cuenta ya aprobada (podrá postularse de inmediato)",
                       variable=self.aprobado, font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO,
                       activebackground=config.BLANCO, anchor="w").pack(fill="x", padx=18, pady=(14, 16))

    def _valores(self):
        return {campo: self.campos[campo].get() for campo in self.campos}

    def _revisar_documento(self, tipo, ruta):
        error = self.controlador.validar_documento(tipo, ruta)
        if error:
            self.archivos[tipo].error(error)
        else:
            self.archivos[tipo].sin_error()

    def _revisar(self, campo):
        if self.campos[campo].get().strip() == "":
            return
        error = self.controlador.validar_campo(campo, self._valores())
        if error:
            self.campos[campo].error(error)
        else:
            self.campos[campo].sin_error()

    def _guardar(self):
        rutas = {tipo: campo.ruta for tipo, campo in self.archivos.items()}
        respuesta = self.controlador.crear(self._valores(), rutas, self.aprobado.get())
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
