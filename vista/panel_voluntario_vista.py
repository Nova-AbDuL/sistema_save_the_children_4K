# Vista del panel del voluntario
# Barra de arriba con logo, pestañas y usuario, y debajo la página que se esté viendo
# Cambiar de pestaña es destruir la página actual y crear la nueva

import tkinter as tk

import config
from utilidades import sesion
from utilidades.componentes import BarraSuperior
from vista.ventanas_cuenta import VentanaAcerca, VentanaCambiarContrasena
from vista.ventanas_voluntario import VentanaEstados
from vista.voluntario_actividades_vista import ActividadesVista
from vista.voluntario_todas_vista import ActividadesTodasVista
from vista.voluntario_horas_vista import HorasVista
from vista.voluntario_perfil_vista import PerfilVista
from vista.voluntario_postulaciones_vista import PostulacionesVista

PESTANAS = [
    ("actividades", "Actividades"),
    ("postulaciones", "Mis postulaciones"),
    ("horas", "Mis horas"),
]
PAGINAS = {
    "actividades": ActividadesVista,
    "todas": ActividadesTodasVista,
    "postulaciones": PostulacionesVista,
    "horas": HorasVista,
    "perfil": PerfilVista,
}


class PanelVoluntarioVista(tk.Frame):
    def __init__(self, ventana, controlador, cuenta, al_cerrar_sesion, al_donar):
        super().__init__(ventana, bg=config.FONDO)
        self.controlador = controlador
        self.cuenta = cuenta
        self.donar = al_donar  # las páginas llaman a panel.donar()
        self.pagina = None

        opciones = [
            ("Cambiar contraseña", lambda: VentanaCambiarContrasena(self, cuenta)),
            ("¿Qué significan los estados?", lambda: VentanaEstados(self, controlador.textos_estados())),
            ("Acerca del sistema", lambda: VentanaAcerca(self, cuenta)),
        ]
        self.barra = BarraSuperior(self, PESTANAS, self.ir_a, "Voluntario", sesion.obtener()["nombre"],
                                   opciones, lambda: self.ir_a("perfil"), al_cerrar_sesion)
        self.barra.pack(fill="x")
        self.zona = tk.Frame(self, bg=config.FONDO)
        self.zona.pack(fill="both", expand=True)
        self.ir_a("actividades")

    def ir_a(self, nombre):
        if self.pagina is not None:
            self.pagina.destroy()
        self.pagina = PAGINAS[nombre](self.zona, self.controlador, self)
        self.pagina.pack(fill="both", expand=True)
        self.barra.marcar("actividades" if nombre == "todas" else nombre)
