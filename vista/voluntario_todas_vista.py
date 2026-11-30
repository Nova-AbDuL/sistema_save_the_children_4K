# Vista con la lista completa de actividades abiertas, con foto
# Se llega con Ver todas

import tkinter as tk

import config
from utilidades import imagenes, tema
from utilidades.componentes import Pagina, Tarjeta, boton_pequeno, enlace, linea_con_icono, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_voluntario import VentanaMotivo


class ActividadesTodasVista(Pagina):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre)
        self.controlador = controlador
        self.panel = panel
        self.cargar()

    def cargar(self):
        respuesta = self.controlador.datos_inicio()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self.limpiar()
        cabecera = tk.Frame(self.cuerpo, bg=config.FONDO)
        cabecera.pack(fill="x", pady=(26, 10))
        tk.Label(cabecera, text="Todas las actividades", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(side="left")
        enlace(cabecera, "← Volver al inicio", lambda: self.panel.ir_a("actividades")).pack(side="right")

        actividades = respuesta.datos["actividades"]
        if not actividades:
            tk.Label(self.cuerpo, text="Por ahora no hay actividades abiertas. ¡Vuelve pronto!",
                     font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
            return
        for actividad in actividades:
            self._tarjeta_actividad(actividad)

    def _tarjeta_actividad(self, a):
        tarjeta = Tarjeta(self.cuerpo, relleno=12)
        tarjeta.pack(fill="x", pady=5)
        fila = tarjeta.interior
        fila.columnconfigure(1, weight=1)

        # Columna 0, foto
        tk.Label(fila, image=imagenes.foto_actividad(a["imagen"], 200, 126, a["color"]),
                 bg=config.BLANCO).grid(row=0, column=0, rowspan=2, sticky="n")

        # Columna 1, datos de la actividad
        info = tk.Frame(fila, bg=config.BLANCO)
        info.grid(row=0, column=1, sticky="nsew", padx=16)
        etiquetas = tk.Frame(info, bg=config.BLANCO)
        etiquetas.pack(anchor="w")
        tk.Label(etiquetas, text=a["categoria"], font=tema.f(8, "bold"), fg=config.BLANCO, bg=a["color"],
                 padx=8, pady=1).pack(side="left")
        if a["estado"] == "en_curso":
            pildora(etiquetas, "en_curso").pack(side="left", padx=6)
        tk.Label(info, text=a["nombre"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=420, justify="left").pack(anchor="w", pady=(4, 4))
        linea_con_icono(info, "calendario", a["fecha_texto"] + "  ·  " + a["horario"]).pack(anchor="w", pady=1)
        linea_con_icono(info, "inicio", a["lugar"]).pack(anchor="w", pady=1)
        linea_con_icono(info, "voluntarios", a["cupos_texto"]).pack(anchor="w", pady=1)

        # Columna 2, botón o estado
        accion = tk.Frame(fila, bg=config.BLANCO)
        accion.grid(row=0, column=2, sticky="ne")
        if a["accion"] == "postular":
            boton_pequeno(accion, a["texto_boton"], lambda act=a: self._postular(act)).pack()
        elif a["accion"] == "ya_postulo":
            tk.Label(accion, text="Tu postulación", font=tema.f(8), fg=config.GRIS, bg=config.BLANCO).pack(anchor="e")
            pildora(accion, a["mi_estado"]).pack(anchor="e", pady=(2, 0))
        else:
            boton_pequeno(accion, a["texto_boton"], None, "gris").pack()

    def _postular(self, actividad):
        VentanaMotivo(self, actividad["nombre"],
                      lambda motivo: self.controlador.postular(actividad["id_actividad"], motivo),
                      self.cargar)
