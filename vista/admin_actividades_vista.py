# Vista del módulo Actividades del administrador
# Filtros por estado, búsqueda, tabla y panel de detalle con los botones de acción
# Solo dibuja, lo que se decide lo hace el controlador

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import imagenes, tema
from utilidades.componentes import Tarjeta, ZonaDesplazable, boton_pequeno, enlace, linea_con_icono, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_actividad import VentanaActividad
from vista.ventanas_coordinador import VentanaElegir


class AdminActividadesVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filtro = "programada"
        self.id_seleccionado = None
        self.botones_filtro = {}

        encabezado = tk.Frame(self, bg=config.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(24, 12))
        textos = tk.Frame(encabezado, bg=config.FONDO)
        textos.pack(side="left")
        tk.Label(textos, text="Actividades", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w")
        tk.Label(textos, text="Crea, edita y haz seguimiento de las actividades de la organización.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
        boton_pequeno(encabezado, "+ Nueva actividad", self._nueva).pack(side="right")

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
        caja = tk.Entry(buscar, textvariable=self.texto_busqueda, font=tema.f(10), width=22, bd=0, relief="flat",
                        highlightthickness=1, highlightbackground=config.GRIS_CLARO, highlightcolor=config.ROJO)
        caja.pack(side="left", ipady=5, padx=(0, 6))
        caja.bind("<Return>", lambda e: self.cargar())
        boton_pequeno(buscar, "Buscar", self.cargar).pack(side="left")
        tk.Label(fila, text="Nombre:", font=tema.f(9), fg=config.GRIS, bg=config.FONDO).pack(side="right", padx=8)

    def _armar_cuerpo(self):
        cuerpo = tk.Frame(self, bg=config.FONDO)
        cuerpo.pack(fill="both", expand=True, padx=28, pady=14)

        izquierda = Tarjeta(cuerpo, relleno=10)
        izquierda.pack(side="left", fill="both", expand=True)
        columnas = (("nombre", "Actividad", 190), ("categoria", "Categoría", 90), ("fecha", "Fecha", 90),
                    ("horario", "Horario", 100), ("lugar", "Lugar", 120), ("cupos", "Cupos", 55),
                    ("estado", "Estado", 80))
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

        self.detalle = tk.Frame(cuerpo, bg=config.FONDO, width=350)
        self.detalle.pack(side="left", fill="y", padx=(14, 0))
        self.detalle.pack_propagate(False)
        self._detalle_vacio()

    # datos
    def cargar(self):
        """Pide la lista al controlador y la pinta, mantiene la fila seleccionada si sigue ahí"""
        respuesta = self.controlador.datos_lista(self.filtro, self.texto_busqueda.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos
        self._pintar_filtros(datos["conteos"])
        self.tabla.delete(*self.tabla.get_children())
        for f in datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_actividad"]), values=(
                f["nombre"], f["categoria"], f["fecha"], f["horario"], f["lugar"], f["cupos"],
                tema.ESTADOS[f["estado"]][2]))
        if self.id_seleccionado is not None and self.tabla.exists(str(self.id_seleccionado)):
            self.tabla.selection_set(str(self.id_seleccionado))
            self._mostrar_detalle()  # por si cambió algo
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
        tk.Label(self.detalle, text="Selecciona una actividad de la tabla\npara ver sus datos.", font=tema.f(10),
                 fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _pintar_detalle(self, d):
        self._limpiar_detalle()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior

        # Parte fija: nombre, estado y botones
        tk.Label(interior, text=d["nombre"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=290, justify="left").pack(anchor="w")
        pildora(interior, d["estado"]).pack(anchor="w", pady=(4, 8))
        if d["acciones"]:
            botones = tk.Frame(interior, bg=config.BLANCO)
            botones.pack(fill="x", pady=(0, 6))
            for clave, texto, estilo in d["acciones"]:
                boton_pequeno(botones, texto, lambda c=clave: self._accion(c, d), estilo).pack(side="left", padx=(0, 8))
        tk.Frame(interior, height=1, bg=config.GRIS_CLARO).pack(fill="x")

        # Lo demás va en una zona con scroll
        zona = ZonaDesplazable(interior)
        zona.pack(fill="both", expand=True)
        z = zona.interior
        tk.Label(z, image=imagenes.foto_actividad(d["imagen"], 290, 130, d["color"]), bg=config.BLANCO).pack(pady=(10, 6))
        tk.Label(z, text=d["categoria"], font=tema.f(8, "bold"), fg=config.BLANCO, bg=d["color"],
                 padx=8, pady=1).pack(anchor="w")
        tk.Label(z, text=d["descripcion"], font=tema.f(9), fg=config.GRIS, bg=config.BLANCO,
                 wraplength=290, justify="left").pack(anchor="w", pady=(6, 6))
        for icono, texto in (("calendario", d["fecha_texto"]), ("reloj", d["horario"]),
                             ("inicio", d["lugar"]), ("voluntarios", d["cupos_texto"])):
            linea_con_icono(z, icono, texto).pack(anchor="w", pady=1)

        tk.Label(z, text="Postulaciones", font=tema.f(9, "bold"), fg=config.ROJO,
                 bg=config.BLANCO).pack(anchor="w", pady=(10, 2))
        for texto, cantidad in d["postulaciones"]:
            fila = tk.Frame(z, bg=config.BLANCO)
            fila.pack(fill="x")
            tk.Label(fila, text=texto, font=tema.f(9), fg=config.GRIS, bg=config.BLANCO, width=14,
                     anchor="w").pack(side="left")
            tk.Label(fila, text=str(cantidad), font=tema.f(9, "bold"), fg=config.NEGRO,
                     bg=config.BLANCO).pack(side="left")
        self._pintar_coordinadores(z, d)

    def _pintar_coordinadores(self, z, d):
        """Lista de coordinadores de la actividad con Quitar y el botón para agregar"""
        tk.Label(z, text="Coordinadores", font=tema.f(9, "bold"), fg=config.ROJO,
                 bg=config.BLANCO).pack(anchor="w", pady=(12, 2))
        if not d["coordinadores"]:
            tk.Label(z, text="Sin coordinador asignado.", font=tema.f(9), fg=config.GRIS,
                     bg=config.BLANCO).pack(anchor="w")
        for id_coordinador, nombre in d["coordinadores"]:
            fila = tk.Frame(z, bg=config.BLANCO)
            fila.pack(fill="x", pady=1)
            tk.Label(fila, text=nombre, font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO).pack(side="left")
            if d["coordinadores_editables"]:
                enlace(fila, "Quitar", lambda i=id_coordinador, n=nombre: self._quitar_coordinador(d, i, n),
                       fondo=config.BLANCO).pack(side="right")
        if d["coordinadores_editables"]:
            boton_pequeno(z, "+ Agregar coordinador", lambda: self._agregar_coordinador(d),
                          "borde").pack(anchor="w", pady=(6, 0))

    def _agregar_coordinador(self, d):
        respuesta = self.controlador.coordinadores_disponibles(d["id_actividad"])
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        VentanaElegir(self, "Agregar coordinador", f"Coordinador para \"{d['nombre']}\"", respuesta.datos,
                      lambda i: self.controlador.agregar_coordinador(d["id_actividad"], i), self._al_seleccionar_otra_vez)

    def _quitar_coordinador(self, d, id_coordinador, nombre):
        if not messagebox.askyesno("Confirmar", f"¿Quitar a {nombre} de \"{d['nombre']}\"?", parent=self):
            return
        mostrar_respuesta(self.controlador.quitar_coordinador(d["id_actividad"], id_coordinador), self)
        self._al_seleccionar_otra_vez()

    def _al_seleccionar_otra_vez(self):
        """Vuelve a dibujar el detalle de la actividad elegida"""
        self._mostrar_detalle()

    # acciones
    def _nueva(self):
        VentanaActividad(self, self.controlador, self._despues_de_guardar)

    def _despues_de_guardar(self, id_actividad):
        # Si la actividad guardada no se ve con el filtro actual se pasa a Todas
        self.filtro = None
        self.id_seleccionado = id_actividad
        self.cargar()

    def _accion(self, clave, d):
        if clave == "editar":
            VentanaActividad(self, self.controlador, self._despues_de_guardar, d["id_actividad"], d["formulario"])
            return
        if clave == "iniciar":
            pregunta = f"¿Marcar \"{d['nombre']}\" como en curso?"
            hacer = self.controlador.iniciar
        elif clave == "finalizar":
            pregunta = f"¿Finalizar \"{d['nombre']}\"? Ya no se podrán cambiar sus asistencias."
            hacer = self.controlador.finalizar
        else:
            pregunta = f"¿Seguro que quieres cancelar \"{d['nombre']}\"?"
            if d["pendientes"] or d["aceptadas"]:
                pregunta += (f"\n\nSus postulaciones quedarán canceladas ({d['pendientes']} pendientes y "
                             f"{d['aceptadas']} aceptadas).")
            hacer = self.controlador.cancelar
        if not messagebox.askyesno("Confirmar", pregunta, parent=self):
            return
        respuesta = hacer(d["id_actividad"])
        mostrar_respuesta(respuesta, self)
        self.cargar()
