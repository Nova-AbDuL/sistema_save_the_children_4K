# Aquí se crean los controladores y se elige qué pantalla mostrar

from tkinter import messagebox

import ttkbootstrap as ttk

import config
from controlador.admin_actividades_controlador import AdminActividadesControlador
from controlador.admin_coordinadores_controlador import AdminCoordinadoresControlador
from controlador.admin_postulaciones_controlador import AdminPostulacionesControlador
from controlador.admin_voluntarios_controlador import AdminVoluntariosControlador
from controlador.asistencia_controlador import AsistenciaControlador
from controlador.asistencia_coordinador_controlador import AsistenciaCoordinadorControlador
from controlador.admin_donaciones_controlador import AdminDonacionesControlador
from controlador.bitacora_controlador import BitacoraControlador
from controlador.cuenta_controlador import CuentaControlador
from controlador.donar_controlador import DonarControlador
from controlador.inicio_controlador import InicioControlador
from controlador.equipo_coordinador_controlador import EquipoCoordinadorControlador
from controlador.inicio_coordinador_controlador import InicioCoordinadorControlador
from controlador.login_controlador import LoginControlador
from controlador.recojos_controlador import RecojosControlador
from controlador.recuperar_controlador import RecuperarControlador
from controlador.registro_controlador import RegistroControlador
from controlador.reportes_controlador import ReportesControlador
from controlador.voluntario_controlador import VoluntarioControlador
from utilidades import sesion
from utilidades.widgets import centrar_ventana
from vista.donar_vista import DonarVista
from vista.login_vista import LoginVista
from vista.panel_admin_vista import PanelAdminVista
from vista.panel_coordinador_vista import PanelCoordinadorVista
from vista.panel_voluntario_vista import PanelVoluntarioVista
from vista.registro_vista import RegistroVista

# Ventana principal de la app cambia de pantalla borrando lo anterior
class App(ttk.Window):

    def __init__(self):
        super().__init__(themename="flatly")
        self.title(config.NOMBRE_APP + " - " + config.SUBTITULO_APP)
        self.login_controlador = LoginControlador()
        self.recuperar_controlador = RecuperarControlador()
        self.registro_controlador = RegistroControlador()
        self.voluntario_controlador = VoluntarioControlador()
        self.admin_voluntarios_controlador = AdminVoluntariosControlador()
        self.admin_actividades_controlador = AdminActividadesControlador()
        self.admin_postulaciones_controlador = AdminPostulacionesControlador()
        self.asistencia_controlador = AsistenciaControlador()
        self.admin_donaciones_controlador = AdminDonacionesControlador()
        self.donar_controlador = DonarControlador()
        self.bitacora_controlador = BitacoraControlador()
        self.reportes_controlador = ReportesControlador()
        self.inicio_controlador = InicioControlador()
        self.admin_coordinadores_controlador = AdminCoordinadoresControlador()
        self.asistencia_coordinador_controlador = AsistenciaCoordinadorControlador()
        self.recojos_controlador = RecojosControlador()
        self.equipo_controlador = EquipoCoordinadorControlador()
        self.inicio_coordinador_controlador = InicioCoordinadorControlador()
        self.cuenta_controlador = CuentaControlador()
        self.mostrar_login()

    def limpiar(self):
        for widget in self.winfo_children():
            widget.destroy()

    def mostrar_login(self):
        self.limpiar()
        self.minsize(0, 0)
        self.resizable(False, False)
        login = LoginVista(self, self.login_controlador, self.recuperar_controlador, al_entrar=self.entrar, al_registrar=self.mostrar_registro, al_donar=self.abrir_donacion)
        login.pack(fill="both", expand=True)
        self.update_idletasks()
        centrar_ventana(self, login.ANCHO, login.winfo_reqheight())  # el alto depende del contenido

    def mostrar_registro(self):
        self.limpiar()
        self.resizable(True, True)
        self.minsize(720, 480)
        RegistroVista(self, self.registro_controlador, al_volver=self.mostrar_login,
                      al_terminar=self.mostrar_login).pack(fill="both", expand=True)
        centrar_ventana(self, 960, 760)

    #Se llama cuando el login sale bien y abre el panel según el rol
    def entrar(self, datos):
        sesion.iniciar(datos)
        if datos["id_rol"] == config.ROL_ADMINISTRADOR:
            self.mostrar_panel(lambda: PanelAdminVista(self, self.admin_voluntarios_controlador,
                                                         self.admin_actividades_controlador,
                                                         self.admin_postulaciones_controlador,
                                                         self.asistencia_controlador,
                                                         self.admin_donaciones_controlador,
                                                         self.bitacora_controlador,
                                                         self.reportes_controlador,
                                                         self.inicio_controlador,
                                                         self.admin_coordinadores_controlador,
                                                         self.cuenta_controlador, self.cerrar_sesion),
                              ancho_minimo=1300)  # el admin tiene más pestañas
        elif datos["id_rol"] == config.ROL_VOLUNTARIO:
            self.mostrar_panel(lambda: PanelVoluntarioVista(self, self.voluntario_controlador, self.cuenta_controlador,
                                                            self.cerrar_sesion, self.abrir_donacion))
        elif datos["id_rol"] == config.ROL_COORDINADOR:
            self.mostrar_panel(lambda: PanelCoordinadorVista(self, self.inicio_coordinador_controlador,
                                                             self.equipo_controlador,
                                                             self.asistencia_coordinador_controlador,
                                                             self.recojos_controlador, self.cuenta_controlador,
                                                             self.cerrar_sesion))
        else:
            sesion.cerrar()
            messagebox.showerror("Error", "Tu cuenta tiene un rol desconocido.")

    def mostrar_panel(self, crear_panel, ancho_minimo=1000):
        #crear_panel es una función que devuelve el panel armado
        self.limpiar()
        self.resizable(True, True)
        self.minsize(ancho_minimo, 600)
        crear_panel().pack(fill="both", expand=True)
        centrar_ventana(self, max(1200, ancho_minimo), 700)

    def cerrar_sesion(self):
        sesion.cerrar()
        self.mostrar_login()

    def abrir_donacion(self):
        #Pantalla de donar (desde el login o desde el panel del voluntario)
        self.limpiar()
        self.resizable(True, True)
        self.minsize(720, 480)
        DonarVista(self, self.donar_controlador, al_volver=self.volver_de_donar).pack(fill="both", expand=True)
        centrar_ventana(self, 760, 760)

    def volver_de_donar(self):
        #Si hay sesión vuelve al panel del voluntario, si no al login
        datos = sesion.obtener()
        if datos is None:
            self.mostrar_login()
        else:
            self.entrar(datos)


if __name__ == "__main__":
    App().mainloop()
