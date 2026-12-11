# VISTA de la pantalla pública "Quiero donar" (no hace falta tener cuenta).
# Muestra el formulario de donación. No valida nada por su cuenta: le pregunta al controlador.

import tkinter as tk
from tkinter import messagebox

import config
from utilidades.widgets import AreaDesplazable, boton, mostrar_respuesta
from vista.formulario_donacion import FormularioDonacion


class DonarVista(tk.Frame):
    def __init__(self, ventana, controlador, al_volver):
        """controlador: el DonarControlador.
        al_volver: se llama al presionar "Volver" o cuando la donación se guardó."""
        super().__init__(ventana, bg=config.BLANCO)
        self.controlador = controlador
        self.al_volver = al_volver
        self.guardando = False

        barra = tk.Frame(self, bg=config.ROJO, height=76)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        volver = tk.Label(barra, text="← Volver", font=(config.FUENTE, 10, "bold"),
                          fg=config.BLANCO, bg=config.ROJO, cursor="hand2")
        volver.pack(side="left", padx=(28, 24))
        volver.bind("<Button-1>", lambda e: self.al_volver())
        textos = tk.Frame(barra, bg=config.ROJO)
        textos.pack(side="left", pady=12)
        tk.Label(textos, text="Quiero donar", font=(config.FUENTE, 18, "bold"),
                 fg=config.BLANCO, bg=config.ROJO).pack(anchor="w")
        tk.Label(textos, text="No necesitas cuenta. Escribe tu CI/NIT: si ya donaste antes, no repites tus datos.",
                 font=(config.FUENTE, 9), fg=config.ROJO_CLARO, bg=config.ROJO).pack(anchor="w")

        respuesta = controlador.abrir_formulario()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            metodos = []
        else:
            metodos = respuesta.datos

        self.area = AreaDesplazable(self, ancho_maximo=560)
        self.area.pack(fill="both", expand=True)
        self.formulario = FormularioDonacion(
            self.area.contenido, controlador, metodos, buscador=controlador.buscar_donante,
            texto_boton="Continuar", texto_existe="Ya donaste antes. Registrado como:",
            texto_nuevo="Es tu primera donación. Completa tus datos.")
        self.formulario.pack(fill="x", padx=20)
        pie = tk.Frame(self.area.contenido, bg=config.BLANCO, width=380, height=120)
        pie.pack(pady=(26, 34))
        pie.pack_propagate(False)
        boton(pie, "DONAR", self.donar, "rojo", pady=(0, 0), margen=0)
        boton(pie, "CANCELAR", self.al_volver, "borde", pady=(10, 0), margen=0)

    def donar(self):
        if self.guardando:
            return
        self.guardando = True
        try:
            respuesta = self.controlador.donar(self.formulario.valores())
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
        messagebox.showinfo(respuesta.titulo, respuesta.mensaje, parent=self)
        self.al_volver()
