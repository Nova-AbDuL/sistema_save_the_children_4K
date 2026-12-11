# Ventana del módulo Donaciones:
#   VentanaDonacion -> el administrador registra una donación (dinero o en especie)
# Solo dibuja: las reglas están en el controlador.

import tkinter as tk
from tkinter import messagebox

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import AreaDesplazable, CampoLinea, mostrar_respuesta
from vista.formulario_donacion import FormularioDonacion
from vista.ventanas_voluntario import VentanaBase


class VentanaDonacion(VentanaBase):
    def __init__(self, padre, controlador, al_terminar):
        super().__init__(padre, "Registrar donación", 620, 640)
        self.controlador = controlador
        self.al_terminar = al_terminar
        self.guardando = False

        respuesta = controlador.abrir_formulario()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            self.destroy()
            return

        tk.Label(self, text="Registrar donación", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(20, 0))
        tk.Label(self, text="Busca al donante por su CI o NIT. La donación queda confirmada.",
                 font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", padx=28)

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(side="bottom", fill="x", padx=28, pady=14)
        boton_pequeno(botones, "Guardar donación", self._guardar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

        self.area = AreaDesplazable(self, ancho_maximo=560)
        self.area.pack(fill="both", expand=True, padx=(10, 0))
        self.formulario = FormularioDonacion(self.area.contenido, controlador, respuesta.datos["metodos"],
                                             buscador=controlador.buscar_donante, fecha_hoy=respuesta.datos["hoy"])
        self.formulario.pack(fill="x", padx=18, pady=(0, 20))

    def _guardar(self):
        if self.guardando:
            return
        if self.formulario.estado_busqueda is None:
            messagebox.showwarning("Busca al donante", "Primero escribe la cédula o el NIT y presiona "
                                   "\"Buscar donante\".", parent=self)
            return
        self.guardando = True
        try:
            respuesta = self.controlador.registrar(self.formulario.valores())
        finally:
            self.guardando = False
        self.formulario.mostrar_errores(respuesta.errores)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            campo = self.formulario.primer_error(respuesta.errores)
            if campo is not None:
                self.area.ir_a(campo)
                campo.enfocar()
            return
        mostrar_respuesta(respuesta, self)
        self.destroy()
        self.al_terminar()



TITULOS_DONANTE = {
    "ci_nit": "CÉDULA DE IDENTIDAD O NIT", "razon_social": "NOMBRE DE LA EMPRESA", "nombres": "NOMBRES",
    "apellido_paterno": "APELLIDO PATERNO", "apellido_materno": "APELLIDO MATERNO (OPCIONAL)",
    "correo": "CORREO ELECTRÓNICO", "telefono": "TELÉFONO", "direccion": "DIRECCIÓN",
}


class VentanaEditarDonante(VentanaBase):
    """El administrador corrige los datos de un donante (incluido el CI/NIT)."""

    def __init__(self, padre, controlador, id_donante, al_terminar):
        super().__init__(padre, "Editar donante", 520, 640)
        self.controlador = controlador
        self.id_donante = id_donante
        self.al_terminar = al_terminar
        self.guardando = False

        respuesta = controlador.datos_donante(id_donante)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            self.destroy()
            return
        self.tipo = respuesta.datos["tipo"]

        tk.Label(self, text="Editar donante", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(20, 0))
        tk.Label(self, text=f"{self.tipo}. Sus donaciones anteriores se conservan. Los cambios quedan en la bitácora.",
                 font=tema.f(9), fg=config.GRIS, bg=config.BLANCO, wraplength=460,
                 justify="left").pack(anchor="w", padx=28)

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(side="bottom", fill="x", padx=28, pady=14)
        boton_pequeno(botones, "Guardar cambios", self._guardar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

        area = AreaDesplazable(self, ancho_maximo=460)
        area.pack(fill="both", expand=True, padx=(10, 0))
        self.area = area
        self.campos = {}
        for clave in respuesta.datos["campos"]:
            campo = CampoLinea(area.contenido, TITULOS_DONANTE[clave], margen=18)
            campo.entrada.insert(0, respuesta.datos["valores"][clave])
            campo.enlazar("<FocusOut>", lambda e, c=clave: self._revisar(c))
            self.campos[clave] = campo

    def _valores(self):
        return {clave: campo.get() for clave, campo in self.campos.items()}

    def _revisar(self, clave):
        campo = self.campos[clave]
        if campo.get().strip() == "" and clave == "apellido_materno":
            campo.sin_error()
            return
        mensaje = self.controlador.validar_campo_donante(clave, self._valores(), self.tipo)
        campo.error(mensaje) if mensaje else campo.sin_error()

    def _guardar(self):
        if self.guardando:
            return
        self.guardando = True
        try:
            respuesta = self.controlador.editar_donante(self.id_donante, self._valores())
        finally:
            self.guardando = False
        for campo in self.campos.values():
            campo.sin_error()
        for clave, mensaje in respuesta.errores.items():
            if clave in self.campos:
                self.campos[clave].error(mensaje)
        mostrar_respuesta(respuesta, self)
        if respuesta.ok:
            self.destroy()
            self.al_terminar()
            return
        for clave in self.campos:
            if clave in respuesta.errores:
                self.area.ir_a(self.campos[clave])
                self.campos[clave].enfocar()
                break
