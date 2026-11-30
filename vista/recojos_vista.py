# Vista Recojos del coordinador, las donaciones que debe recoger en el domicilio del donante
# Tabla a la izquierda y detalle con los botones a la derecha
# Solo dibuja

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import tema
from utilidades.componentes import Tarjeta, ZonaDesplazable, boton_pequeno, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_voluntario import VentanaMotivo


class RecojosVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filtro = "asignado"
        self.id_seleccionado = None
        self.botones_filtro = {}

        tk.Label(self, text="Recojos", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w", padx=28, pady=(24, 0))
        tk.Label(self, text="Donaciones que debes recoger en el domicilio del donante.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w", padx=28, pady=(0, 8))

        fila = tk.Frame(self, bg=config.FONDO)
        fila.pack(fill="x", padx=28)
        for clave, texto in self.controlador.filtros():
            boton = tk.Label(fila, text=texto, font=tema.f(9, "bold"), padx=14, pady=6, cursor="hand2")
            boton.pack(side="left", padx=(0, 6))
            boton.bind("<Button-1>", lambda e, c=clave: self._elegir_filtro(c))
            self.botones_filtro[clave] = (boton, texto)

        cuerpo = tk.Frame(self, bg=config.FONDO)
        cuerpo.pack(fill="both", expand=True, padx=28, pady=14)
        izquierda = Tarjeta(cuerpo, relleno=10)
        izquierda.pack(side="left", fill="both", expand=True)
        columnas = (("fecha", "Fecha", 90), ("donante", "Donante", 170), ("que", "Qué recoger", 190),
                    ("direccion", "Dirección", 220))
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
        respuesta = self.controlador.datos_lista(self.filtro)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos
        for clave, (boton, texto) in self.botones_filtro.items():
            activo = clave == self.filtro
            boton.config(text=f"{texto} ({datos['conteos'].get(clave, 0)})",
                         bg=config.ROJO if activo else config.BLANCO,
                         fg=config.BLANCO if activo else config.GRIS)
        self.tabla.delete(*self.tabla.get_children())
        for f in datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_donacion"]),
                              values=(f["fecha"], f["donante"], f["que"], f["direccion"]))
        if self.id_seleccionado is not None and self.tabla.exists(str(self.id_seleccionado)):
            self.tabla.selection_set(str(self.id_seleccionado))
        else:
            self.id_seleccionado = None
            self._detalle_vacio()

    def _elegir_filtro(self, clave):
        self.filtro = clave
        self.id_seleccionado = None
        self.cargar()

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
        tk.Label(self.detalle, text="Selecciona un recojo de la tabla\npara ver los datos del donante.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _pintar_detalle(self, d):
        self._limpiar_detalle()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior
        tk.Label(interior, text=d["titulo"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=310, justify="left").pack(anchor="w")
        pildora(interior, d["estado"]).pack(anchor="w", pady=(4, 8))
        if d["acciones"]:
            botones = tk.Frame(interior, bg=config.BLANCO)
            botones.pack(fill="x", pady=(0, 6))
            for clave, texto, estilo in d["acciones"]:
                boton_pequeno(botones, texto, lambda c=clave: self._accion(c, d), estilo).pack(side="left", padx=(0, 8))
        tk.Frame(interior, height=1, bg=config.GRIS_CLARO).pack(fill="x")
        zona = ZonaDesplazable(interior)
        zona.pack(fill="both", expand=True)
        for campo, valor in d["filas"]:
            fila = tk.Frame(zona.interior, bg=config.BLANCO)
            fila.pack(fill="x", pady=2)
            tk.Label(fila, text=campo, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO, width=16,
                     anchor="nw").pack(side="left", anchor="n")
            tk.Label(fila, text=valor, font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO, anchor="w",
                     wraplength=170, justify="left").pack(side="left", anchor="n")

    # acciones
    def _accion(self, clave, d):
        if clave == "no_recogido":
            VentanaMotivo(self, d["titulo"], lambda motivo: self.controlador.no_se_pudo(d["id_donacion"], motivo),
                          self._despues, titulo="No se pudo recoger", encabezado="No se pudo realizar",
                          pregunta="¿Por qué no se pudo recoger?", boton="Guardar",
                          nota="Entre 5 y 100 caracteres. El administrador lo verá.")
            return
        if not messagebox.askyesno("Recojo", "¿Ya recogiste esta donación?", parent=self):
            return
        mostrar_respuesta(self.controlador.marcar_recogido(d["id_donacion"]), self)
        self._despues()

    def _despues(self):
        self.cargar()
        if self.id_seleccionado is not None:
            self._mostrar_detalle()
