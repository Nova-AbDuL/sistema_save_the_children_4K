# Vista de Mi perfil, solo lectura

import tkinter as tk

import config
from utilidades import tema
from utilidades.componentes import Pagina, Tarjeta, pildora
from utilidades.widgets import mostrar_respuesta


class PerfilVista(Pagina):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre)
        respuesta = controlador.datos_perfil()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos

        cabecera = tk.Frame(self.cuerpo, bg=config.FONDO)
        cabecera.pack(fill="x", pady=(26, 4))
        tk.Label(cabecera, text="Mi perfil", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(side="left")
        fila_nombre = tk.Frame(self.cuerpo, bg=config.FONDO)
        fila_nombre.pack(fill="x", pady=(0, 10))
        tk.Label(fila_nombre, text=datos["nombre"], font=tema.f(12), fg=config.GRIS, bg=config.FONDO).pack(side="left")
        pildora(fila_nombre, datos["estado"]).pack(side="left", padx=10)

        for titulo, filas in datos["secciones"]:
            tarjeta = Tarjeta(self.cuerpo, relleno=16)
            tarjeta.pack(fill="x", pady=6)
            tk.Label(tarjeta.interior, text=titulo, font=tema.f(11, "bold"), fg=config.ROJO,
                     bg=config.BLANCO).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
            for numero, (campo, valor) in enumerate(filas, start=1):
                tk.Label(tarjeta.interior, text=campo, font=tema.f(9), fg=config.GRIS, bg=config.BLANCO,
                         width=22, anchor="w").grid(row=numero, column=0, sticky="w", pady=2)
                tk.Label(tarjeta.interior, text=valor, font=tema.f(10), fg=config.NEGRO, bg=config.BLANCO,
                         anchor="w", wraplength=520, justify="left").grid(row=numero, column=1, sticky="w", pady=2)

        tk.Label(self.cuerpo, text="Si algún dato está mal, comunícate con la organización para corregirlo.",
                 font=tema.f(9), fg=config.GRIS, bg=config.FONDO).pack(anchor="w", pady=(8, 0))
