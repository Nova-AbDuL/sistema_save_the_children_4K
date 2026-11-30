# Ventana del módulo Donaciones
# VentanaDonacion es donde el administrador registra una donación (dinero o en especie)
# Solo dibuja, las reglas están en el controlador

import tkinter as tk
from tkinter import messagebox

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import AreaDesplazable, mostrar_respuesta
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

