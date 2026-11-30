# Vista Voluntarios del coordinador
# Sus actividades programadas a la izquierda y los voluntarios aceptados a la derecha
# con el botón Añadir voluntario
# Solo dibuja

import tkinter as tk
from tkinter import ttk

import config
from utilidades import tema
from utilidades.componentes import Tarjeta, ZonaDesplazable, boton_pequeno, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_coordinador import VentanaElegir


class EquipoVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.id_seleccionado = None

        tk.Label(self, text="Voluntarios", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w", padx=28, pady=(24, 0))
        tk.Label(self, text="Añade voluntarios a las actividades programadas que coordinas.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w", padx=28, pady=(0, 8))

        cuerpo = tk.Frame(self, bg=config.FONDO)
        cuerpo.pack(fill="both", expand=True, padx=28, pady=14)
        izquierda = Tarjeta(cuerpo, relleno=10)
        izquierda.pack(side="left", fill="both", expand=True)
        columnas = (("nombre", "Actividad", 230), ("fecha", "Fecha", 90), ("horario", "Horario", 120),
                    ("cupos", "Cupos", 90))
        self.tabla = ttk.Treeview(izquierda.interior, columns=[c[0] for c in columnas], show="headings",
                                  selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        barra = ttk.Scrollbar(izquierda.interior, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar)

        self.detalle = tk.Frame(cuerpo, bg=config.FONDO, width=360)
        self.detalle.pack(side="left", fill="y", padx=(14, 0))
        self.detalle.pack_propagate(False)
        self._detalle_vacio()
        self.cargar()

    # datos
    def cargar(self):
        respuesta = self.controlador.datos_lista()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self.tabla.delete(*self.tabla.get_children())
        for f in respuesta.datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_actividad"]),
                              values=(f["nombre"], f["fecha"], f["horario"], f["cupos"]))
        if self.id_seleccionado is not None and self.tabla.exists(str(self.id_seleccionado)):
            self.tabla.selection_set(str(self.id_seleccionado))
        else:
            self.id_seleccionado = None
            self._detalle_vacio()

    def _al_seleccionar(self, evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        self.id_seleccionado = int(seleccion[0])
        self._mostrar_detalle()

    def _mostrar_detalle(self):
        respuesta = self.controlador.datos_detalle(self.id_seleccionado)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self._pintar_detalle(respuesta.datos)

    # detalle
    def _limpiar_detalle(self):
        for widget in self.detalle.winfo_children():
            widget.destroy()

    def _detalle_vacio(self):
        self._limpiar_detalle()
        tk.Label(self.detalle, text="Selecciona una actividad de la tabla\npara ver sus voluntarios.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _pintar_detalle(self, d):
        self._limpiar_detalle()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior
        tk.Label(interior, text=d["titulo"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=310, justify="left").pack(anchor="w")
        pildora(interior, d["estado"]).pack(anchor="w", pady=(4, 4))
        tk.Label(interior, text=d["cupos"], font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w")
        if d["aviso"]:
            tk.Label(interior, text=d["aviso"], font=tema.f(9), fg=config.ROJO, bg=config.BLANCO,
                     wraplength=310, justify="left").pack(anchor="w", pady=(4, 0))
        if d["acciones"]:
            botones = tk.Frame(interior, bg=config.BLANCO)
            botones.pack(fill="x", pady=(8, 6))
            for clave, texto, estilo in d["acciones"]:
                boton_pequeno(botones, texto, lambda: self._anadir(d), estilo).pack(side="left")
        tk.Frame(interior, height=1, bg=config.GRIS_CLARO).pack(fill="x", pady=(6, 0))
        tk.Label(interior, text="Voluntarios aceptados", font=tema.f(9, "bold"), fg=config.ROJO,
                 bg=config.BLANCO).pack(anchor="w", pady=(8, 2))
        zona = ZonaDesplazable(interior)
        zona.pack(fill="both", expand=True)
        if not d["voluntarios"]:
            tk.Label(zona.interior, text="Todavía no hay voluntarios aceptados.", font=tema.f(9), fg=config.GRIS,
                     bg=config.BLANCO).pack(anchor="w")
        for nombre, detalle in d["voluntarios"]:
            tk.Label(zona.interior, text=nombre, font=tema.f(9, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                     anchor="w").pack(fill="x", pady=(4, 0))
            tk.Label(zona.interior, text=detalle, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO,
                     anchor="w", wraplength=310, justify="left").pack(fill="x")

    # acciones
    def _anadir(self, d):
        respuesta = self.controlador.voluntarios_disponibles(d["id_actividad"])
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        VentanaElegir(self, "Añadir voluntario", f"Añadir un voluntario a {d['titulo']}", respuesta.datos,
                      lambda id_voluntario: self.controlador.anadir(d["id_actividad"], id_voluntario),
                      self._despues, boton="Añadir", etiqueta="Voluntario")

    def _despues(self):
        self.cargar()
        if self.id_seleccionado is not None:
            self._mostrar_detalle()
