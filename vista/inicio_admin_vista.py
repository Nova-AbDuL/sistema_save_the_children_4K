# Vista de Inicio del administrador
# Saludo, lo que espera una decisión, un resumen de números,
# las próximas actividades y los últimos movimientos
# Solo dibuja

import tkinter as tk

import config
from utilidades import imagenes, tema
from utilidades.componentes import Pagina, Tarjeta, enlace, pildora, tarjeta_estadistica
from utilidades.widgets import mostrar_respuesta


class InicioAdminVista(Pagina):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre)
        self.panel = panel
        respuesta = controlador.datos_inicio()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        d = respuesta.datos
        c = self.cuerpo

        tk.Label(c, text=d["saludo"], font=tema.f(20, "bold"), fg=config.NEGRO, bg=config.FONDO).pack(
            anchor="w", pady=(26, 0))
        tk.Label(c, text=d["fecha"].capitalize(), font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")

        # Por atender
        texto = ("Hay cosas esperando tu revisión" if d["pendientes_total"] else "No hay nada pendiente. ¡Buen trabajo!")
        tk.Label(c, text=texto, font=tema.f(12, "bold"), fg=config.NEGRO, bg=config.FONDO).pack(anchor="w", pady=(20, 8))
        fila = self._fila(c)
        for i, (icono, titulo, numero, modulo) in enumerate(d["por_atender"]):
            tarjeta = tarjeta_estadistica(fila, icono, titulo, numero, "Revisar →" if numero else "",
                                          (lambda m=modulo: panel.ir_a(m)) if numero else None)
            tarjeta.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))

        # Resumen
        tk.Label(c, text="Resumen", font=tema.f(12, "bold"), fg=config.NEGRO, bg=config.FONDO).pack(anchor="w",
                                                                                                      pady=(22, 8))
        fila = self._fila(c)
        for i, (icono, titulo, valor) in enumerate(d["resumen"]):
            tarjeta_estadistica(fila, icono, titulo, valor).grid(row=0, column=i, sticky="nsew",
                                                                 padx=(0 if i == 0 else 8, 0))

        # Actividades y movimientos
        abajo = tk.Frame(c, bg=config.FONDO)
        abajo.pack(fill="x", pady=(22, 0))
        abajo.columnconfigure((0, 1), weight=1, uniform="abajo")
        self._actividades(abajo, d["actividades"]).grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self._movimientos(abajo, d["movimientos"]).grid(row=0, column=1, sticky="nsew", padx=(8, 0))

    @staticmethod
    def _fila(padre):
        fila = tk.Frame(padre, bg=config.FONDO)
        fila.pack(fill="x")
        fila.columnconfigure((0, 1, 2, 3), weight=1, uniform="tarjetas")
        return fila

    def _actividades(self, padre, actividades):
        tarjeta = Tarjeta(padre, relleno=16)
        tk.Label(tarjeta.interior, text="Actividades en curso y próximas", font=tema.f(11, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w")
        if not actividades:
            tk.Label(tarjeta.interior, text="No hay actividades programadas.", font=tema.f(9), fg=config.GRIS,
                     bg=config.BLANCO).pack(anchor="w", pady=(8, 0))
        for a in actividades:
            fila = tk.Frame(tarjeta.interior, bg=config.BLANCO)
            fila.pack(fill="x", pady=(10, 0))
            datos = tk.Frame(fila, bg=config.BLANCO)
            datos.pack(side="left")
            tk.Label(datos, text=a["nombre"], font=tema.f(10, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
            tk.Label(datos, text=a["cuando"] + " · " + a["cupos"], font=tema.f(9), fg=config.GRIS,
                     bg=config.BLANCO).pack(anchor="w")
            pildora(fila, a["estado"]).pack(side="right")
        enlace(tarjeta.interior, "Ver todas →", lambda: self.panel.ir_a("actividades"), config.BLANCO).pack(
            anchor="w", pady=(12, 0))
        return tarjeta

    def _movimientos(self, padre, movimientos):
        tarjeta = Tarjeta(padre, relleno=16)
        tk.Label(tarjeta.interior, text="Últimos movimientos", font=tema.f(11, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w")
        if not movimientos:
            tk.Label(tarjeta.interior, text="Todavía no hay movimientos.", font=tema.f(9), fg=config.GRIS,
                     bg=config.BLANCO).pack(anchor="w", pady=(8, 0))
        for m in movimientos:
            tk.Label(tarjeta.interior, text=m["cuando"], font=tema.f(8), fg=config.GRIS, bg=config.BLANCO).pack(
                anchor="w", pady=(10, 0))
            tk.Label(tarjeta.interior, text=m["texto"], font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO,
                     wraplength=400, justify="left").pack(anchor="w")
        enlace(tarjeta.interior, "Ver la bitácora →", lambda: self.panel.ir_a("bitacora"), config.BLANCO).pack(
            anchor="w", pady=(12, 0))
        return tarjeta
