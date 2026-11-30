# Ventanas emergentes del panel de usuario
# VentanaCambiarContrasena, VentanaPerfilCuenta y VentanaAcerca

import tkinter as tk

import config
from utilidades import tema
from utilidades.componentes import boton_pequeno
from utilidades.widgets import CampoLinea, mostrar_respuesta
from vista.ventanas_voluntario import VentanaBase


class VentanaCambiarContrasena(VentanaBase):
    def __init__(self, padre, controlador):
        super().__init__(padre, "Cambiar contraseña", 440, 500)
        self.controlador = controlador
        tk.Label(self, text="Cambiar contraseña", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=30, pady=(24, 4))
        tk.Label(self, text="Mínimo 8 caracteres, con al menos una letra y un número.", font=tema.f(9),
                 fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", padx=30, pady=(0, 6))

        # Cada CampoLinea se coloca solo con el margen indicado
        self.campos = {
            "actual": CampoLinea(self, "Contraseña actual", oculto=True, margen=30),
            "nueva": CampoLinea(self, "Contraseña nueva", oculto=True, margen=30),
            "repetida": CampoLinea(self, "Repite la nueva contraseña", oculto=True, margen=30),
        }

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(fill="x", padx=30, pady=22)
        boton_pequeno(botones, "Guardar", self._guardar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

    def _guardar(self):
        respuesta = self.controlador.cambiar_contrasena(
            self.campos["actual"].get(), self.campos["nueva"].get(), self.campos["repetida"].get())
        for campo in self.campos.values():
            campo.sin_error()
        if not respuesta.ok:
            for nombre, mensaje in respuesta.errores.items():
                self.campos[nombre].error(mensaje)
            if not respuesta.errores:
                mostrar_respuesta(respuesta, self)
            return
        mostrar_respuesta(respuesta, self)
        self.destroy()


class VentanaPerfilCuenta(VentanaBase):
    """Datos de la cuenta (usuario, correo, rol), la usa el administrador"""

    def __init__(self, padre, controlador):
        super().__init__(padre, "Mi perfil", 440, 360)
        tk.Label(self, text="Mi perfil", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=30, pady=(24, 10))
        respuesta = controlador.datos_cuenta()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            self.destroy()
            return
        for campo, valor in respuesta.datos:
            fila = tk.Frame(self, bg=config.BLANCO)
            fila.pack(fill="x", padx=30, pady=3)
            tk.Label(fila, text=campo, font=tema.f(9), fg=config.GRIS, bg=config.BLANCO, width=18,
                     anchor="w").pack(side="left")
            tk.Label(fila, text=valor, font=tema.f(10), fg=config.NEGRO, bg=config.BLANCO).pack(side="left")
        boton_pequeno(self, "Cerrar", self.destroy).pack(side="bottom", anchor="e", padx=30, pady=22)


class VentanaAcerca(VentanaBase):
    def __init__(self, padre, controlador):
        super().__init__(padre, "Acerca del sistema", 460, 340)
        tk.Label(self, text="Acerca del sistema", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=30, pady=(24, 10))
        for campo, valor in controlador.datos_acerca():
            fila = tk.Frame(self, bg=config.BLANCO)
            fila.pack(fill="x", padx=30, pady=3)
            tk.Label(fila, text=campo, font=tema.f(9), fg=config.GRIS, bg=config.BLANCO, width=14,
                     anchor="nw").pack(side="left", anchor="n")
            tk.Label(fila, text=valor, font=tema.f(10), fg=config.NEGRO, bg=config.BLANCO, wraplength=280,
                     justify="left").pack(side="left")
        boton_pequeno(self, "Cerrar", self.destroy).pack(side="bottom", anchor="e", padx=30, pady=22)
