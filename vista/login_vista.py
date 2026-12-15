# Vista del login
import tkinter as tk

import config
from utilidades.cabecera import crear_cabecera
from utilidades.widgets import CampoLinea, boton, mostrar_respuesta
from vista.recuperar_vista import VentanaRecuperar


class LoginVista(tk.Frame):
    ANCHO = 440
    ALTO_CABECERA = 300

    def __init__(self, ventana, controlador, recuperar_controlador, al_entrar, al_registrar, al_donar):
        super().__init__(ventana, bg=config.BLANCO)
        self.ventana = ventana
        self.controlador = controlador
        self.recuperar_controlador = recuperar_controlador
        self.al_entrar = al_entrar
        self.al_registrar = al_registrar
        self.al_donar = al_donar
        self.dibujar()

    def dibujar(self):
        self.imagen_cabecera = crear_cabecera(self.ANCHO, self.ALTO_CABECERA)
        tk.Label(self, image=self.imagen_cabecera, bd=0).pack()

        self.campo_usuario = CampoLinea(self, "USUARIO", margen=40)
        self.campo_clave = CampoLinea(self, "CONTRASEÑA", oculto=True, margen=40)

        boton(self, "INGRESAR", self.ingresar, "rojo", pady=(14, 0))
        enlace = tk.Label(self, text="¿Olvidaste tu contraseña?", font=(config.FUENTE, 9),
                          fg=config.ROJO, bg=config.BLANCO, cursor="hand2")
        enlace.pack(pady=(12, 0))
        enlace.bind("<Button-1>", lambda e: VentanaRecuperar(self.ventana, self.recuperar_controlador))

        tk.Frame(self, height=1, bg=config.GRIS_CLARO).pack(fill="x", padx=40, pady=(18, 14))
        boton(self, "REGISTRARME COMO VOLUNTARIO", self.al_registrar, "borde", pady=(0, 0))
        boton(self, "QUIERO DONAR", self.al_donar, "oscuro", pady=(10, 0))
        tk.Label(self, text="No necesitas cuenta para donar", font=(config.FUENTE, 8),
                 fg=config.GRIS, bg=config.BLANCO).pack(pady=(8, 16))

        self.campo_usuario.enlazar("<Return>", lambda e: self.campo_clave.enfocar())
        self.campo_clave.enlazar("<Return>", lambda e: self.ingresar())
        self.campo_usuario.enfocar()

    def ingresar(self):
        respuesta = self.controlador.ingresar(self.campo_usuario.get(), self.campo_clave.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            if respuesta.tipo == "error":
                self.campo_clave.limpiar()
            return
        self.al_entrar(respuesta.datos)
