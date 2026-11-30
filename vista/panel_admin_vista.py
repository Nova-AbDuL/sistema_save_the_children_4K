# Vista del panel del administrador
# Barra roja arriba con las pestañas y debajo el módulo que se esté viendo
# Los módulos que no existen muestran Próximamente

import tkinter as tk

import config
from utilidades import sesion, tema
from utilidades.componentes import BarraSuperior, Pagina
from vista.admin_actividades_vista import AdminActividadesVista
from vista.admin_coordinadores_vista import AdminCoordinadoresVista
from vista.admin_donaciones_vista import AdminDonacionesVista
from vista.admin_postulaciones_vista import AdminPostulacionesVista
from vista.admin_voluntarios_vista import AdminVoluntariosVista
from vista.bitacora_vista import BitacoraVista
from vista.inicio_admin_vista import InicioAdminVista
from vista.reportes_vista import ReportesVista
from vista.asistencia_vista import AsistenciaVista
from vista.ventanas_cuenta import VentanaAcerca, VentanaCambiarContrasena, VentanaPerfilCuenta

# (clave, texto de la pestaña)
MENU = [
    ("inicio", "Inicio"),
    ("voluntarios", "Voluntarios"),
    ("actividades", "Actividades"),
    ("postulaciones", "Postulaciones"),
    ("asistencia", "Asistencia"),
    ("donaciones", "Donaciones"),
    ("coordinadores", "Coordinadores"),
    ("reportes", "Reportes"),
    ("bitacora", "Bitácora"),
]


class ProximamenteVista(Pagina):
    """Pantalla provisional de los módulos que todavía no se hacen"""

    def __init__(self, padre, titulo):
        super().__init__(padre)
        tk.Label(self.cuerpo, text=titulo, font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w", pady=(26, 4))
        tk.Label(self.cuerpo, text="Este módulo se construirá en una próxima etapa.", font=tema.f(10),
                 fg=config.GRIS, bg=config.FONDO).pack(anchor="w")


class PanelAdminVista(tk.Frame):
    def __init__(self, ventana, controlador_voluntarios, controlador_actividades, controlador_postulaciones,
                 controlador_asistencia, controlador_donaciones, controlador_bitacora, controlador_reportes,
                 controlador_inicio, controlador_coordinadores, cuenta, al_cerrar_sesion):
        super().__init__(ventana, bg=config.FONDO)
        self.controlador_voluntarios = controlador_voluntarios
        self.controlador_actividades = controlador_actividades
        self.controlador_postulaciones = controlador_postulaciones
        self.controlador_asistencia = controlador_asistencia
        self.controlador_donaciones = controlador_donaciones
        self.controlador_bitacora = controlador_bitacora
        self.controlador_reportes = controlador_reportes
        self.controlador_inicio = controlador_inicio
        self.controlador_coordinadores = controlador_coordinadores
        self.modulo = None

        opciones = [
            ("Cambiar contraseña", lambda: VentanaCambiarContrasena(self, cuenta)),
            ("Bitácora", lambda: self.ir_a("bitacora")),
            ("Acerca del sistema", lambda: VentanaAcerca(self, cuenta)),
        ]
        self.barra = BarraSuperior(self, MENU, self.ir_a, "Administrador", sesion.obtener()["nombre"],
                                   opciones, lambda: VentanaPerfilCuenta(self, cuenta), al_cerrar_sesion)
        self.barra.pack(fill="x")
        self.zona = tk.Frame(self, bg=config.FONDO)
        self.zona.pack(fill="both", expand=True)
        self.ir_a("inicio")

    def ir_a(self, clave):
        if self.modulo is not None:
            self.modulo.destroy()
        if clave == "inicio":
            self.modulo = InicioAdminVista(self.zona, self.controlador_inicio, self)
        elif clave == "voluntarios":
            self.modulo = AdminVoluntariosVista(self.zona, self.controlador_voluntarios, self)
        elif clave == "actividades":
            self.modulo = AdminActividadesVista(self.zona, self.controlador_actividades, self)
        elif clave == "postulaciones":
            self.modulo = AdminPostulacionesVista(self.zona, self.controlador_postulaciones, self)
        elif clave == "asistencia":
            self.modulo = AsistenciaVista(self.zona, self.controlador_asistencia, self)
        elif clave == "donaciones":
            self.modulo = AdminDonacionesVista(self.zona, self.controlador_donaciones, self)
        elif clave == "coordinadores":
            self.modulo = AdminCoordinadoresVista(self.zona, self.controlador_coordinadores, self)
        elif clave == "reportes":
            self.modulo = ReportesVista(self.zona, self.controlador_reportes, self)
        elif clave == "bitacora":
            self.modulo = BitacoraVista(self.zona, self.controlador_bitacora, self)
        else:
            titulo = next(texto for c, texto in MENU if c == clave)
            self.modulo = ProximamenteVista(self.zona, titulo)
        self.modulo.pack(fill="both", expand=True)
        self.barra.marcar(clave)
