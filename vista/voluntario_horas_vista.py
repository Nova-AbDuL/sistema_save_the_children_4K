# Vista de las horas de voluntariado, solo cuentan las actividades a las que asistió

import tkinter as tk
from tkinter import ttk

import config
from utilidades import tema
from utilidades.componentes import Pagina, Tarjeta, tarjeta_estadistica
from utilidades.widgets import mostrar_respuesta


class HorasVista(Pagina):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre)
        respuesta = controlador.datos_horas()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos

        tk.Label(self.cuerpo, text="Mis horas", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w", pady=(26, 4))
        tk.Label(self.cuerpo, text="Las horas se suman cuando el administrador marca tu asistencia a una actividad.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w", pady=(0, 12))

        fila = tk.Frame(self.cuerpo, bg=config.FONDO)
        fila.pack(fill="x")
        fila.columnconfigure((0, 1), weight=1, uniform="estadistica")
        tarjeta_estadistica(fila, "check", "Actividades realizadas", datos["actividades_realizadas"]).grid(
            row=0, column=0, sticky="ew", padx=(0, 8))
        tarjeta_estadistica(fila, "reloj", "Total de horas", datos["total_horas"]).grid(
            row=0, column=1, sticky="ew", padx=(8, 0))

        tarjeta = Tarjeta(self.cuerpo, relleno=14)
        tarjeta.pack(fill="x", pady=(16, 0))
        if not datos["filas"]:
            tk.Label(tarjeta.interior, text="Todavía no tienes horas registradas.", font=tema.f(10),
                     fg=config.GRIS, bg=config.BLANCO).pack(anchor="w")
            return

        tabla = ttk.Treeview(tarjeta.interior, columns=("actividad", "fecha", "lugar", "horas"),
                             show="headings", height=min(max(len(datos["filas"]), 3), 10))
        for columna, titulo, ancho in (("actividad", "Actividad", 300), ("fecha", "Fecha", 110),
                                       ("lugar", "Lugar", 220), ("horas", "Horas", 70)):
            tabla.heading(columna, text=titulo)
            tabla.column(columna, width=ancho, anchor="w")
        for fila_datos in datos["filas"]:
            tabla.insert("", "end", values=fila_datos)
        tabla.pack(fill="x")
