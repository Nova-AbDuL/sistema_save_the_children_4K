# Vista con la lista de todas las postulaciones del voluntario

import tkinter as tk
from tkinter import messagebox

import config
from utilidades import tema
from utilidades.componentes import Pagina, Tarjeta, boton_pequeno, enlace, linea_con_icono, pildora, titulo_seccion
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_voluntario import VentanaEstados


class PostulacionesVista(Pagina):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre)
        self.controlador = controlador
        self.panel = panel
        self.cargar()

    def cargar(self):
        respuesta = self.controlador.datos_postulaciones()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self.limpiar()
        cabecera = tk.Frame(self.cuerpo, bg=config.FONDO)
        cabecera.pack(fill="x", pady=(26, 10))
        tk.Label(cabecera, text="Mis postulaciones", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(side="left")
        enlace(cabecera, "¿Qué significan los estados?",
               lambda: VentanaEstados(self, self.controlador.textos_estados())).pack(side="right")

        if not respuesta.datos:
            tk.Label(self.cuerpo, text="Aún no te has postulado a ninguna actividad.\nVe a la pestaña Actividades para empezar.",
                     font=tema.f(10), fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="w", pady=10)
            return
        for p in respuesta.datos:
            self._tarjeta(p)

    def _tarjeta(self, p):
        tarjeta = Tarjeta(self.cuerpo, relleno=14)
        tarjeta.pack(fill="x", pady=5)
        fila = tarjeta.interior
        fila.columnconfigure(1, weight=1)

        tk.Frame(fila, bg=p["color"], width=6).grid(row=0, column=0, sticky="ns", padx=(0, 14))

        info = tk.Frame(fila, bg=config.BLANCO)
        info.grid(row=0, column=1, sticky="w")
        tk.Label(info, text=p["nombre"], font=tema.f(12, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
        linea_con_icono(info, "calendario", p["fecha_texto"] + "  ·  " + p["horario"]).pack(anchor="w", pady=1)
        linea_con_icono(info, "inicio", p["lugar"]).pack(anchor="w", pady=1)
        texto = "Enviada el " + p["enviada"]
        if p["designado"]:
            texto = "Te asignó un administrador el " + p["enviada"]
        tk.Label(info, text=texto, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", pady=(4, 0))

        derecha = tk.Frame(fila, bg=config.BLANCO)
        derecha.grid(row=0, column=2, sticky="ne")
        pildora(derecha, p["estado"]).pack(anchor="e")
        if p["puede_retirar"]:
            boton_pequeno(derecha, "Retirar", lambda x=p: self._retirar(x), "borde").pack(anchor="e", pady=(8, 0))

        # Mensaje según el estado
        if p["estado"] == "rechazada":
            comentario = p["observacion"] or "El administrador no dejó ningún comentario."
            caja = tk.Frame(fila, bg=config.ROJO_CLARO)
            caja.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(10, 0))
            tk.Label(caja, text="Comentario del administrador: " + comentario, font=tema.f(9),
                     fg=config.ROJO_OSCURO, bg=config.ROJO_CLARO, wraplength=720, justify="left").pack(anchor="w", padx=12, pady=8)
        elif p["estado"] == "cancelada":
            tk.Label(fila, text=(p["observacion"] or "Cancelada") + ". Puedes volver a postularte desde Actividades.",
                     font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).grid(row=1, column=0, columnspan=3, sticky="w",
                                                                            pady=(10, 0))
        elif p["estado"] == "aceptada":
            tk.Label(fila, text="¡Fuiste aceptado! Te esperamos en la actividad.", font=tema.f(9, "bold"),
                     fg="#1F7A44", bg=config.BLANCO).grid(row=1, column=0, columnspan=3, sticky="w", pady=(10, 0))

    def _retirar(self, p):
        if not messagebox.askyesno("Retirar postulación",
                                   "¿Seguro que quieres retirar tu postulación a \"" + p["nombre"] + "\"?",
                                   parent=self):
            return
        respuesta = self.controlador.retirar(p["id_postulacion"])
        mostrar_respuesta(respuesta, self)
        if respuesta.ok:
            self.cargar()
