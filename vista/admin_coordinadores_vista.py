# Vista del módulo Coordinadores del administrador
# Filtros (activos e inactivos), búsqueda, tabla y detalle con Desactivar y Reactivar
# Nuevo coordinador abre una ventana
# Solo dibuja

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import tema
from utilidades import documentos
from utilidades.componentes import bloque_documentos, Tarjeta, ZonaDesplazable, boton_pequeno, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_coordinador import VentanaCoordinador


class AdminCoordinadoresVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filtro = 1
        self.id_seleccionado = None
        self.botones_filtro = {}

        encabezado = tk.Frame(self, bg=config.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(24, 12))
        textos = tk.Frame(encabezado, bg=config.FONDO)
        textos.pack(side="left")
        tk.Label(textos, text="Coordinadores", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w")
        tk.Label(textos, text="Crea las cuentas de quienes controlan la asistencia y recogen donaciones.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
        boton_pequeno(encabezado, "+ Nuevo coordinador", self._nuevo).pack(side="right")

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
        columnas = (("nombre", "Nombre", 190), ("usuario", "Usuario", 110), ("telefono", "Teléfono", 90),
                    ("actividades", "Actividades", 80), ("recojos", "Recojos", 60), ("estado", "Cuenta", 70))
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

        self.detalle = tk.Frame(cuerpo, bg=config.FONDO, width=330)
        self.detalle.pack(side="left", fill="y", padx=(14, 0))
        self.detalle.pack_propagate(False)
        self._detalle_vacio()

    # datos
    def cargar(self):
        respuesta = self.controlador.datos_lista(self.filtro, self.texto_busqueda.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos
        self._pintar_filtros(datos["conteos"])
        self.tabla.delete(*self.tabla.get_children())
        for f in datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_coordinador"]), values=(
                f["nombre"], f["usuario"], f["telefono"], f["actividades"], f["recojos"],
                tema.ESTADOS[f["estado"]][2]))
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

    # panel de detalle
    def _limpiar_detalle(self):
        for widget in self.detalle.winfo_children():
            widget.destroy()

    def _detalle_vacio(self):
        self._limpiar_detalle()
        tk.Label(self.detalle, text="Selecciona un coordinador de la tabla\npara ver sus datos.", font=tema.f(10),
                 fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _pintar_detalle(self, d):
        self._limpiar_detalle()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior

        tk.Label(interior, text=d["nombre"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=280, justify="left").pack(anchor="w")
        pildora(interior, d["estado"]).pack(anchor="w", pady=(4, 8))
        botones = tk.Frame(interior, bg=config.BLANCO)
        botones.pack(fill="x", pady=(0, 6))
        for clave, texto, estilo in d["acciones"]:
            boton_pequeno(botones, texto, lambda c=clave: self._accion(c), estilo).pack(side="left", padx=(0, 8))
        tk.Frame(interior, height=1, bg=config.GRIS_CLARO).pack(fill="x")
        bloque_documentos(interior, d["documentos"], self._abrir_documento, self._verificar_documento)
        tk.Frame(interior, height=1, bg=config.GRIS_CLARO).pack(fill="x", pady=(8, 0))

        zona = ZonaDesplazable(interior)
        zona.pack(fill="both", expand=True)
        for campo, valor in d["filas"]:
            fila = tk.Frame(zona.interior, bg=config.BLANCO)
            fila.pack(fill="x", pady=2)
            tk.Label(fila, text=campo, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO, width=18,
                     anchor="nw").pack(side="left", anchor="n")
            tk.Label(fila, text=valor, font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO, anchor="w",
                     wraplength=130, justify="left").pack(side="left", anchor="n")

    # documentos
    def _abrir_documento(self, id_usuario, tipo):
        respuesta = self.controlador.abrir_documento(id_usuario, tipo)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        try:
            documentos.abrir(respuesta.datos["ruta"])
        except OSError:
            messagebox.showerror("Error", "No se pudo abrir el archivo con ningún programa.", parent=self)

    def _verificar_documento(self, id_usuario, tipo):
        respuesta = self.controlador.verificar_documento(id_usuario, tipo)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
        self._mostrar_detalle()

    # acciones
    def _nuevo(self):
        VentanaCoordinador(self, self.controlador, self._despues_de_crear)

    def _despues_de_crear(self):
        self.filtro = 1
        self.id_seleccionado = None
        self.cargar()

    def _accion(self, clave):
        pregunta = self.controlador.mensaje_confirmar(self.id_seleccionado, clave)
        if not pregunta.ok:
            mostrar_respuesta(pregunta, self)
            return
        if not messagebox.askyesno("Confirmar", pregunta.datos, parent=self):
            return
        mostrar_respuesta(self.controlador.cambiar_cuenta(self.id_seleccionado, clave), self)
        self.cargar()
        if self.id_seleccionado is not None:
            self._mostrar_detalle()
