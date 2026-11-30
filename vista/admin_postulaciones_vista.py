# Vista del módulo Postulaciones del administrador
# Filtros por estado y actividad, búsqueda, tabla y panel de detalle con Aceptar y Rechazar
# El botón Designar voluntario abre una ventana
# Solo dibuja, las reglas están en el controlador

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import tema
from utilidades.componentes import Tarjeta, ZonaDesplazable, boton_pequeno, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_postulacion import VentanaDesignar
from vista.ventanas_voluntario import VentanaMotivo

TODAS = "Todas las actividades"


class AdminPostulacionesVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filtro = "pendiente"
        self.id_actividad = None  # None es todas las actividades
        self.id_seleccionado = None
        self.botones_filtro = {}
        self.actividades = {}  # texto de la lista a id_actividad

        encabezado = tk.Frame(self, bg=config.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(24, 12))
        textos = tk.Frame(encabezado, bg=config.FONDO)
        textos.pack(side="left")
        tk.Label(textos, text="Postulaciones", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w")
        tk.Label(textos, text="Acepta o rechaza a quienes se postularon, o designa voluntarios directamente.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
        boton_pequeno(encabezado, "+ Designar voluntario", self._designar).pack(side="right")

        self._armar_filtros()
        self._armar_cuerpo()
        self.cargar()

    # armado
    def _armar_filtros(self):
        fila = tk.Frame(self, bg=config.FONDO)
        fila.pack(fill="x", padx=28)
        for clave, texto in self.controlador.filtros():
            boton = tk.Label(fila, text=texto, font=tema.f(9, "bold"), padx=14, pady=6, cursor="hand2")
            boton.pack(side="left", padx=(0, 6))
            boton.bind("<Button-1>", lambda e, c=clave: self._elegir_filtro(c))
            self.botones_filtro[clave] = (boton, texto)

        # Lista de actividades
        respuesta = self.controlador.actividades_filtro()
        opciones = [TODAS]
        if respuesta.ok:
            for id_actividad, texto in respuesta.datos:
                self.actividades[texto] = id_actividad
                opciones.append(texto)
        self.lista_actividades = ttk.Combobox(fila, values=opciones, state="readonly", font=tema.f(9), width=34)
        self.lista_actividades.set(TODAS)
        self.lista_actividades.pack(side="left", padx=(10, 0))
        self.lista_actividades.bind("<<ComboboxSelected>>", self._elegir_actividad)

        # Búsqueda a la derecha
        self.texto_busqueda = tk.StringVar()
        buscar = tk.Frame(fila, bg=config.FONDO)
        buscar.pack(side="right")
        caja = tk.Entry(buscar, textvariable=self.texto_busqueda, font=tema.f(10), width=20, bd=0, relief="flat",
                        highlightthickness=1, highlightbackground=config.GRIS_CLARO, highlightcolor=config.ROJO)
        caja.pack(side="left", ipady=5, padx=(0, 6))
        caja.bind("<Return>", lambda e: self.cargar())
        boton_pequeno(buscar, "Buscar", self.cargar).pack(side="left")

    def _armar_cuerpo(self):
        cuerpo = tk.Frame(self, bg=config.FONDO)
        cuerpo.pack(fill="both", expand=True, padx=28, pady=14)

        izquierda = Tarjeta(cuerpo, relleno=10)
        izquierda.pack(side="left", fill="both", expand=True)
        columnas = (("voluntario", "Voluntario", 190), ("actividad", "Actividad", 190), ("postulacion", "Fecha", 90),
                    ("origen", "Origen", 80), ("estado", "Estado", 80))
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

        self.detalle = tk.Frame(cuerpo, bg=config.FONDO, width=340)
        self.detalle.pack(side="left", fill="y", padx=(14, 0))
        self.detalle.pack_propagate(False)
        self._detalle_vacio()

    # datos
    def cargar(self):
        respuesta = self.controlador.datos_lista(self.filtro, self.id_actividad, self.texto_busqueda.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos
        self._pintar_filtros(datos["conteos"])
        self.tabla.delete(*self.tabla.get_children())
        for f in datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_postulacion"]), values=(
                f["voluntario"], f["actividad"], f["postulacion"], f["origen"], tema.ESTADOS[f["estado"]][2]))
        if self.id_seleccionado is not None and self.tabla.exists(str(self.id_seleccionado)):
            self.tabla.selection_set(str(self.id_seleccionado))
        else:
            self.id_seleccionado = None
            self._detalle_vacio()

    def _pintar_filtros(self, conteos):
        for clave, (boton, texto) in self.botones_filtro.items():
            cantidad = conteos["todos"] if clave is None else conteos.get(clave, 0)
            activo = clave == self.filtro
            boton.config(text=f"{texto} ({cantidad})",
                         bg=config.ROJO if activo else config.BLANCO,
                         fg=config.BLANCO if activo else config.GRIS)

    def _elegir_filtro(self, clave):
        self.filtro = clave
        self.id_seleccionado = None
        self.cargar()

    def _elegir_actividad(self, evento):
        self.id_actividad = self.actividades.get(self.lista_actividades.get())  # Todas es None
        self.id_seleccionado = None
        self.cargar()

    def _al_seleccionar(self, evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        self.id_seleccionado = int(seleccion[0])
        respuesta = self.controlador.datos_detalle(self.id_seleccionado)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self._pintar_detalle(respuesta.datos)

    # panel de detalle
    def _limpiar_detalle(self):
        for widget in self.detalle.winfo_children():
            widget.destroy()

    def _detalle_vacio(self):
        self._limpiar_detalle()
        tk.Label(self.detalle, text="Selecciona una postulación de la tabla\npara ver sus datos.", font=tema.f(10),
                 fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _pintar_detalle(self, d):
        self._limpiar_detalle()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior

        tk.Label(interior, text=d["nombre"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=280, justify="left").pack(anchor="w")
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
                     wraplength=150, justify="left").pack(side="left", anchor="n")

    # acciones
    def _accion(self, clave, d):
        if clave == "rechazar":
            VentanaMotivo(self, d["actividad"],
                          lambda motivo: self.controlador.rechazar(d["id_postulacion"], motivo), self.cargar,
                          titulo="Rechazar postulación", encabezado="Rechazar a " + d["nombre"] + " en",
                          pregunta="Motivo del rechazo (opcional)", boton="Rechazar",
                          nota="Máximo 200 caracteres. El voluntario lo verá en Mis postulaciones.")
            return
        if not messagebox.askyesno("Confirmar", f"¿Aceptar a {d['nombre']} en \"{d['actividad']}\"?", parent=self):
            return
        mostrar_respuesta(self.controlador.aceptar(d["id_postulacion"]), self)
        self.cargar()

    def _designar(self):
        VentanaDesignar(self, self.controlador, self._despues_de_designar)

    def _despues_de_designar(self):
        self.filtro = "aceptada"
        self.id_seleccionado = None
        self.cargar()
