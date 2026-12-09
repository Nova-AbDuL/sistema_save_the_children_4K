# VISTA del módulo "Voluntarios" del administrador:
# filtros por estado, búsqueda, tabla y panel de detalle con los botones de acción.
# Solo dibuja: todo lo que decide lo hace el controlador.

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import documentos, tema
from utilidades.componentes import bloque_documentos, Tarjeta, ZonaDesplazable, boton_pequeno, pildora
from utilidades.widgets import mostrar_respuesta
from controlador.admin_voluntario_nuevo_controlador import AdminVoluntarioNuevoControlador
from vista.ventana_evaluacion import VentanaEvaluacion
from vista.ventana_voluntario_nuevo import VentanaVoluntarioNuevo
from vista.ventanas_voluntario import VentanaMotivo


class AdminVoluntariosVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filtro = "pendiente"          # filtro que está activo
        self.id_seleccionado = None
        self.botones_filtro = {}

        encabezado = tk.Frame(self, bg=config.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(24, 12))
        textos = tk.Frame(encabezado, bg=config.FONDO)
        textos.pack(side="left")
        tk.Label(textos, text="Voluntarios", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w")
        tk.Label(textos, text="Revisa las solicitudes de registro y administra a los voluntarios.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
        boton_pequeno(encabezado, "+ Nuevo voluntario", self._nuevo).pack(side="right")

        self._armar_filtros()
        self._armar_cuerpo()
        self.cargar()

    # ---------- Armado ----------
    def _armar_filtros(self):
        fila = tk.Frame(self, bg=config.FONDO)
        fila.pack(fill="x", padx=28)
        for clave, texto in self.controlador.filtros():
            boton = tk.Label(fila, text=texto, font=tema.f(9, "bold"), padx=14, pady=6, cursor="hand2")
            boton.pack(side="left", padx=(0, 6))
            boton.bind("<Button-1>", lambda e, c=clave: self._elegir_filtro(c))
            self.botones_filtro[clave] = (boton, texto)

        # Búsqueda a la derecha
        self.texto_busqueda = tk.StringVar()
        buscar = tk.Frame(fila, bg=config.FONDO)
        buscar.pack(side="right")
        caja = tk.Entry(buscar, textvariable=self.texto_busqueda, font=tema.f(10), width=26, bd=0, relief="flat",
                        highlightthickness=1, highlightbackground=config.GRIS_CLARO, highlightcolor=config.ROJO)
        caja.pack(side="left", ipady=5, padx=(0, 6))
        caja.bind("<Return>", lambda e: self.cargar())
        boton_pequeno(buscar, "Buscar", self.cargar).pack(side="left")
        tk.Label(fila, text="Nombre o cédula:", font=tema.f(9), fg=config.GRIS, bg=config.FONDO).pack(side="right", padx=8)

    def _armar_cuerpo(self):
        cuerpo = tk.Frame(self, bg=config.FONDO)
        cuerpo.pack(fill="both", expand=True, padx=28, pady=14)

        # Izquierda: tabla
        izquierda = Tarjeta(cuerpo, relleno=10)
        izquierda.pack(side="left", fill="both", expand=True)
        columnas = (("nombre", "Nombre", 220), ("cedula", "Cédula", 90), ("telefono", "Teléfono", 85),
                    ("registro", "Registro", 95), ("estado", "Estado", 80))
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

        # Derecha: detalle
        self.detalle = tk.Frame(cuerpo, bg=config.FONDO, width=350)
        self.detalle.pack(side="left", fill="y", padx=(14, 0))
        self.detalle.pack_propagate(False)
        self._detalle_vacio()

    # ---------- Datos ----------
    def cargar(self):
        """Pide la lista al controlador y la pinta. Mantiene la fila seleccionada si sigue ahí."""
        respuesta = self.controlador.datos_lista(self.filtro, self.texto_busqueda.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos
        self._pintar_filtros(datos["conteos"])

        self.tabla.delete(*self.tabla.get_children())
        for f in datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_voluntario"]), values=(
                f["nombre"], f["cedula"], f["telefono"], f["registro"],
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
        respuesta = self.controlador.datos_detalle(self.id_seleccionado)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self._pintar_detalle(respuesta.datos)

    # ---------- Panel de detalle ----------
    def _limpiar_detalle(self):
        for widget in self.detalle.winfo_children():
            widget.destroy()

    def _detalle_vacio(self):
        self._limpiar_detalle()
        tk.Label(self.detalle, text="Selecciona un voluntario de la tabla\npara ver sus datos.", font=tema.f(10),
                 fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _pintar_detalle(self, d):
        self._limpiar_detalle()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior

        # Parte fija (siempre visible): nombre, estado y botones de acción
        tk.Label(interior, text=d["nombre"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=290, justify="left").pack(anchor="w")
        pildora(interior, d["estado"]).pack(anchor="w", pady=(4, 8))
        if d["acciones"]:
            botones = tk.Frame(interior, bg=config.BLANCO)
            botones.pack(fill="x", pady=(0, 6))
            for clave, texto, estilo in d["acciones"]:
                boton_pequeno(botones, texto, lambda c=clave: self._accion(c, d), estilo).pack(side="left", padx=(0, 8))
        tk.Frame(interior, height=1, bg=config.GRIS_CLARO).pack(fill="x")

        # Documentos que subió al registrarse: abrir y verificar
        bloque_documentos(interior, d["documentos"], self._abrir, self._verificar)
        tk.Frame(interior, height=1, bg=config.GRIS_CLARO).pack(fill="x", pady=(8, 0))

        # Los datos van en una zona con scroll: si no caben, se desliza hacia abajo
        zona = ZonaDesplazable(interior)
        zona.pack(fill="both", expand=True)
        for titulo, filas in d["secciones"]:
            tk.Label(zona.interior, text=titulo, font=tema.f(9, "bold"), fg=config.ROJO,
                     bg=config.BLANCO).pack(anchor="w", pady=(8, 2))
            for campo, valor in filas:
                fila = tk.Frame(zona.interior, bg=config.BLANCO)
                fila.pack(fill="x")
                tk.Label(fila, text=campo, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO, width=17,
                         anchor="nw").pack(side="left", anchor="n")
                tk.Label(fila, text=valor, font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO, anchor="w",
                         wraplength=150, justify="left").pack(side="left", anchor="n")

    # ---------- Documentos ----------
    def _abrir(self, id_usuario, tipo):
        respuesta = self.controlador.abrir_documento(id_usuario, tipo)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        try:
            documentos.abrir(respuesta.datos["ruta"])
        except OSError:
            messagebox.showerror("Error", "No se pudo abrir el archivo con ningún programa.", parent=self)

    def _verificar(self, id_usuario, tipo):
        respuesta = self.controlador.verificar_documento(id_usuario, tipo)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
        self._al_seleccionar(None)     # vuelve a pedir el detalle para ver el cambio

    # ---------- Acciones ----------
    def _nuevo(self):
        VentanaVoluntarioNuevo(self, AdminVoluntarioNuevoControlador(), self._despues_de_crear)

    def _despues_de_crear(self):
        self.id_seleccionado = None
        self.cargar()

    def _accion(self, clave, d):
        if clave == "evaluar":
            VentanaEvaluacion(self, self.controlador, d["id_voluntario"], d["nombre"], self.cargar)
            return
        if clave == "reactivar":
            VentanaMotivo(self, d["nombre"], lambda motivo: self.controlador.reactivar(d["id_voluntario"], motivo),
                          self.cargar, titulo="Reactivar voluntario", encabezado="Reactivar a",
                          pregunta="¿Por qué se le da otra oportunidad?", boton="Reactivar",
                          nota="Obligatorio (mínimo 5 caracteres). Sus faltas se anulan pero siguen en el historial.")
            return
        pregunta = f"¿Seguro que quieres desactivar a {d['nombre']}?"
        pregunta += "\n\nSus postulaciones a actividades programadas se cancelarán y sus cupos quedarán libres."
        if not messagebox.askyesno("Confirmar", pregunta, parent=self):
            return
        respuesta = self.controlador.cambiar_estado(d["id_voluntario"], clave)
        mostrar_respuesta(respuesta, self)
        self.cargar()
