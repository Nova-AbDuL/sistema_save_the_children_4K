# Ventana del módulo Postulaciones
# VentanaDesignar es donde el administrador elige una actividad y un voluntario y lo pone directo
# Solo dibuja, las reglas están en el controlador

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_voluntario import VentanaBase


class VentanaDesignar(VentanaBase):
    def __init__(self, padre, controlador, al_terminar):
        super().__init__(padre, "Designar voluntario", 540, 400)
        self.controlador = controlador
        self.al_terminar = al_terminar
        self.actividades = {}  # texto de la lista a id_actividad
        self.voluntarios = {}  # texto de la lista a id_voluntario

        tk.Label(self, text="Designar voluntario", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(22, 2))
        tk.Label(self, text="El voluntario queda aceptado en la actividad sin que él se postule.",
                 font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", padx=28)

        tk.Label(self, text="ACTIVIDAD", font=tema.f(8, "bold"), fg=config.GRIS,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(16, 2))
        self.lista_actividad = ttk.Combobox(self, state="readonly", font=tema.f(10))
        self.lista_actividad.pack(fill="x", padx=28)
        self.lista_actividad.bind("<<ComboboxSelected>>", self._al_elegir_actividad)

        tk.Label(self, text="VOLUNTARIO (solo aprobados que aún no están en esa actividad)", font=tema.f(8, "bold"),
                 fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", padx=28, pady=(14, 2))
        self.lista_voluntario = ttk.Combobox(self, state="readonly", font=tema.f(10))
        self.lista_voluntario.pack(fill="x", padx=28)

        self.aviso = tk.Label(self, text="", font=tema.f(9), fg=config.GRIS, bg=config.BLANCO,
                              wraplength=470, justify="left")
        self.aviso.pack(anchor="w", padx=28, pady=(8, 0))

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(side="bottom", fill="x", padx=28, pady=20)
        boton_pequeno(botones, "Designar", self._designar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

        respuesta = self.controlador.actividades_para_designar()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        for id_actividad, texto in respuesta.datos:
            self.actividades[texto] = id_actividad
        self.lista_actividad.config(values=list(self.actividades))
        if not self.actividades:
            self.aviso.config(text="No hay actividades programadas con cupos libres.")

    def _al_elegir_actividad(self, evento):
        respuesta = self.controlador.voluntarios_para_designar(self.actividades[self.lista_actividad.get()])
        self.voluntarios = {}
        self.lista_voluntario.set("")
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        for id_voluntario, texto in respuesta.datos:
            self.voluntarios[texto] = id_voluntario
        self.lista_voluntario.config(values=list(self.voluntarios))
        self.aviso.config(text="" if self.voluntarios else "No hay voluntarios disponibles para esa actividad.")

    def _designar(self):
        respuesta = self.controlador.designar(self.voluntarios.get(self.lista_voluntario.get()),
                                              self.actividades.get(self.lista_actividad.get()))
        mostrar_respuesta(respuesta, self)
        if respuesta.ok:
            self.destroy()
            self.al_terminar()
