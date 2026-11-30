# Ventana de evaluación de admisión, la usa el administrador con un voluntario pendiente
# Muestra el resultado automático y si la decisión final lo cambia pide el motivo
# Solo dibuja, las reglas están en AdminVoluntariosControlador

import tkinter as tk

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import CampoLinea, CampoLista, mostrar_respuesta
from vista.ventanas_voluntario import VentanaBase


class VentanaEvaluacion(VentanaBase):
    def __init__(self, padre, controlador, id_voluntario, nombre, al_terminar):
        super().__init__(padre, "Evaluar solicitud", 480, 640)
        self.controlador = controlador
        self.id_voluntario = id_voluntario
        self.al_terminar = al_terminar

        tk.Label(self, text="Evaluación de admisión", font=tema.f(10), fg=config.GRIS,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(20, 0))
        tk.Label(self, text=nombre, font=tema.f(14, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=420, justify="left").pack(anchor="w", padx=28)

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(side="bottom", fill="x", padx=28, pady=14)
        boton_pequeno(botones, "Guardar evaluación", self._guardar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

        self.campos = {
            "disponibilidad": CampoLista(self, "¿Tiene disponibilidad para participar?", controlador.SI_NO, margen=28),
            "nivel": CampoLista(self, "Nivel educativo", controlador.NIVELES, margen=28),
            "situacion": CampoLista(self, "Situación laboral", controlador.SITUACIONES, margen=28),
        }
        for campo in self.campos.values():
            campo.enlazar("<KeyRelease>", lambda e: self._sugerir())

        self.sugerencia = tk.Label(self, text="", font=tema.f(9, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                                   wraplength=420, justify="left", anchor="w")
        self.sugerencia.pack(fill="x", padx=28, pady=(14, 0))
        self.campos["decision"] = CampoLista(self, "Decisión final", controlador.DECISIONES, margen=28)
        self.campos["motivo"] = CampoLinea(self, "Motivo (obligatorio si cambias el resultado automático)", margen=28)
        self._sugerir()

        # Si faltan documentos por verificar se avisa desde el principio
        respuesta = controlador.datos_evaluacion(id_voluntario)
        if respuesta.ok and respuesta.datos["faltan_documentos"]:
            tk.Label(self, text="Faltan verificar: " + ", ".join(respuesta.datos["faltan_documentos"]) +
                     ".\nNo se puede aprobar hasta verificarlos.", font=tema.f(9), fg=config.ROJO,
                     bg=config.BLANCO, wraplength=420, justify="left").pack(anchor="w", padx=28, pady=(10, 0))

    def _valores(self):
        return {campo: self.campos[campo].get() for campo in self.campos}

    def _sugerir(self):
        respuesta = self.controlador.sugerencia(self.id_voluntario, self._valores())
        if respuesta.ok:
            self.sugerencia.config(text="Resultado automático: " + respuesta.datos["texto"])

    def _guardar(self):
        respuesta = self.controlador.evaluar(self.id_voluntario, self._valores())
        for campo in self.campos.values():
            campo.sin_error()
        for campo, mensaje in respuesta.errores.items():
            self.campos[campo].error(mensaje)
        if not respuesta.ok:
            if not respuesta.errores:
                mostrar_respuesta(respuesta, self)
            return
        mostrar_respuesta(respuesta, self)
        self.destroy()
        self.al_terminar()
