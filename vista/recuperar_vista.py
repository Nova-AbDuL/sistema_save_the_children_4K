# Vista de Olvidaste tu contraseña (ventana emergente)
# Paso 1 se escribe el correo y paso 2 la contraseña nueva

import tkinter as tk

import config
from utilidades.widgets import CampoLinea, boton, centrar_ventana, mostrar_respuesta


class VentanaRecuperar(tk.Toplevel):
    def __init__(self, ventana_padre, controlador):
        super().__init__(ventana_padre)
        self.controlador = controlador
        self.title("Recuperar contraseña")
        self.configure(bg=config.BLANCO)
        self.resizable(False, False)
        centrar_ventana(self, 400, 440)

        # Hace que esta ventana quede encima y bloquee la de atrás hasta cerrarla
        self.transient(ventana_padre)
        self.wait_visibility()
        self.grab_set()

        self.id_usuario = None
        self.paso1 = tk.Frame(self, bg=config.BLANCO)
        self.paso2 = tk.Frame(self, bg=config.BLANCO)
        self.armar_paso1()
        self.armar_paso2()
        self.paso1.pack(fill="both", expand=True)

    def armar_paso1(self):
        tk.Label(self.paso1, text="Recuperar contraseña", font=(config.FUENTE, 16, "bold"),
                 fg=config.NEGRO, bg=config.BLANCO).pack(pady=(30, 4))
        tk.Label(self.paso1, text="Escribe el correo con el que creaste tu cuenta.",
                 font=(config.FUENTE, 9), fg=config.GRIS, bg=config.BLANCO,
                 wraplength=320).pack()
        self.campo_correo = CampoLinea(self.paso1, "CORREO", margen=40)
        boton(self.paso1, "CONTINUAR", self.verificar_correo, "rojo", pady=(14, 0))
        boton(self.paso1, "CANCELAR", self.destroy, "borde", pady=(10, 0))
        self.campo_correo.enlazar("<Return>", lambda e: self.verificar_correo())
        self.campo_correo.enfocar()

    def armar_paso2(self):
        tk.Label(self.paso2, text="Nueva contraseña", font=(config.FUENTE, 16, "bold"),
                 fg=config.NEGRO, bg=config.BLANCO).pack(pady=(30, 4))
        self.etiqueta_hola = tk.Label(self.paso2, text="", font=(config.FUENTE, 9), fg=config.GRIS,
                                      bg=config.BLANCO, wraplength=320)
        self.etiqueta_hola.pack()
        self.campo_nueva = CampoLinea(self.paso2, "NUEVA CONTRASEÑA", oculto=True, margen=40)
        self.campo_repetida = CampoLinea(self.paso2, "REPETIR CONTRASEÑA", oculto=True, margen=40)
        boton(self.paso2, "GUARDAR CONTRASEÑA", self.guardar_contrasena, "rojo", pady=(14, 0))
        boton(self.paso2, "CANCELAR", self.destroy, "borde", pady=(10, 0))
        self.campo_nueva.enlazar("<Return>", lambda e: self.campo_repetida.enfocar())
        self.campo_repetida.enlazar("<Return>", lambda e: self.guardar_contrasena())

    def verificar_correo(self):
        respuesta = self.controlador.verificar_correo(self.campo_correo.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return

        # Pasamos al paso 2
        self.id_usuario = respuesta.datos["id_usuario"]
        self.etiqueta_hola.config(text="Hola, " + respuesta.datos["usuario"] + ". Escribe tu nueva contraseña.")
        self.paso1.pack_forget()
        self.paso2.pack(fill="both", expand=True)
        self.campo_nueva.enfocar()

    def guardar_contrasena(self):
        respuesta = self.controlador.guardar_contrasena(
            self.id_usuario, self.campo_nueva.get(), self.campo_repetida.get())
        mostrar_respuesta(respuesta, self)
        if respuesta.ok:
            self.destroy()
