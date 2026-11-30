# Vista del panel del coordinador
# Misma barra roja con cuatro pestañas (Inicio, Voluntarios, Asistencia y Recojos)
# y debajo el módulo que se esté viendo

import tkinter as tk

import config
from utilidades import sesion
from utilidades.componentes import BarraSuperior
from vista.asistencia_vista import AsistenciaVista
from vista.equipo_vista import EquipoVista
from vista.inicio_coordinador_vista import InicioCoordinadorVista
from vista.recojos_vista import RecojosVista
from vista.ventanas_cuenta import VentanaAcerca, VentanaCambiarContrasena, VentanaPerfilCuenta

MENU = [
    ("inicio", "Inicio"),
    ("voluntarios", "Voluntarios"),
    ("asistencia", "Asistencia"),
    ("recojos", "Recojos"),
]


class PanelCoordinadorVista(tk.Frame):
    def __init__(self, ventana, controlador_inicio, controlador_equipo, controlador_asistencia, controlador_recojos,
                 cuenta, al_cerrar_sesion):
        super().__init__(ventana, bg=config.FONDO)
        self.controlador_inicio = controlador_inicio
        self.controlador_equipo = controlador_equipo
        self.controlador_asistencia = controlador_asistencia
        self.controlador_recojos = controlador_recojos
        self.modulo = None

        opciones = [
            ("Cambiar contraseña", lambda: VentanaCambiarContrasena(self, cuenta)),
            ("Acerca del sistema", lambda: VentanaAcerca(self, cuenta)),
        ]
        self.barra = BarraSuperior(self, MENU, self.ir_a, "Coordinador", sesion.obtener()["nombre"],
                                   opciones, lambda: VentanaPerfilCuenta(self, cuenta), al_cerrar_sesion)
        self.barra.pack(fill="x")
        self.zona = tk.Frame(self, bg=config.FONDO)
        self.zona.pack(fill="both", expand=True)
        self.ir_a("inicio")

    def ir_a(self, clave):
        if self.modulo is not None:
            self.modulo.destroy()
        if clave == "inicio":
            self.modulo = InicioCoordinadorVista(self.zona, self.controlador_inicio, self)
        elif clave == "voluntarios":
            self.modulo = EquipoVista(self.zona, self.controlador_equipo, self)
        elif clave == "asistencia":
            self.modulo = AsistenciaVista(self.zona, self.controlador_asistencia, self)
        else:
            self.modulo = RecojosVista(self.zona, self.controlador_recojos, self)
        self.modulo.pack(fill="both", expand=True)
        self.barra.marcar(clave)
