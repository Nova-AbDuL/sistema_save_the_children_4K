# Vista de Inicio del coordinador, saludo, tres números y sus actividades
# Solo dibuja

import tkinter as tk

import config
from utilidades import tema
from utilidades.componentes import Pagina, Tarjeta, pildora, tarjeta_estadistica
from utilidades.widgets import mostrar_respuesta


class InicioCoordinadorVista(Pagina):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre)
        respuesta = controlador.datos_inicio()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        d = respuesta.datos
        c = self.cuerpo

        tk.Label(c, text=d["saludo"], font=tema.f(20, "bold"), fg=config.NEGRO, bg=config.FONDO).pack(
            anchor="w", pady=(26, 0))
        tk.Label(c, text=d["fecha"].capitalize(), font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")

        tk.Label(c, text="Tu trabajo", font=tema.f(12, "bold"), fg=config.NEGRO, bg=config.FONDO).pack(
            anchor="w", pady=(20, 8))
        fila = tk.Frame(c, bg=config.FONDO)
        fila.pack(fill="x")
        fila.columnconfigure((0, 1, 2), weight=1, uniform="tarjetas")
        for i, (icono, titulo, numero, pestana) in enumerate(d["resumen"]):
            tarjeta = tarjeta_estadistica(fila, icono, titulo, numero, "Abrir →" if pestana and numero else "",
                                          (lambda p=pestana: panel.ir_a(p)) if pestana and numero else None)
            tarjeta.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))

        tarjeta = Tarjeta(c, relleno=16)
        tarjeta.pack(fill="x", pady=(22, 0))
        tk.Label(tarjeta.interior, text="Actividades que coordinas", font=tema.f(11, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w")
        if not d["actividades"]:
            tk.Label(tarjeta.interior, text="Todavía no tienes actividades asignadas. Un administrador te las asignará.",
                     font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", pady=(8, 0))
        for a in d["actividades"]:
            fila = tk.Frame(tarjeta.interior, bg=config.BLANCO)
            fila.pack(fill="x", pady=(10, 0))
            datos = tk.Frame(fila, bg=config.BLANCO)
            datos.pack(side="left")
            tk.Label(datos, text=a["nombre"], font=tema.f(10, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
            tk.Label(datos, text=a["cuando"] + " · " + a["aceptados"], font=tema.f(9), fg=config.GRIS,
                     bg=config.BLANCO).pack(anchor="w")
            pildora(fila, a["estado"]).pack(side="right")
