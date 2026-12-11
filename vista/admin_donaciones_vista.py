# VISTA del módulo "Donaciones" del administrador:
# filtros por estado y por tipo, búsqueda, tabla y panel de detalle con Confirmar / Rechazar
# y el control del recojo. "Registrar donación" abre una ventana. Solo dibuja.

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import tema
from utilidades.componentes import Tarjeta, ZonaDesplazable, boton_pequeno, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_coordinador import VentanaElegir
from vista.ventanas_donacion import VentanaDonacion, VentanaEditarDonante
from vista.ventanas_voluntario import VentanaMotivo

TODOS = "Todos los tipos"


class AdminDonacionesVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filtro = "pendiente"
        self.tipo = None                    # None = todos los tipos
        self.id_seleccionado = None
        self.botones_filtro = {}

        encabezado = tk.Frame(self, bg=config.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(24, 12))
        textos = tk.Frame(encabezado, bg=config.FONDO)
        textos.pack(side="left")
        tk.Label(textos, text="Donaciones", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w")
        tk.Label(textos, text="Confirma las donaciones que llegan por \"Quiero donar\" o registra las que recibes.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
        boton_pequeno(encabezado, "+ Registrar donación", self._registrar).pack(side="right")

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

        self.lista_tipos = ttk.Combobox(fila, values=[TODOS] + self.controlador.tipos_filtro(),
                                        state="readonly", font=tema.f(9), width=16)
        self.lista_tipos.set(TODOS)
        self.lista_tipos.pack(side="left", padx=(10, 0))
        self.lista_tipos.bind("<<ComboboxSelected>>", self._elegir_tipo)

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
        columnas = (("fecha", "Fecha", 90), ("donante", "Donante", 180), ("tipo", "Tipo", 80),
                    ("detalle", "Detalle", 190), ("estado", "Estado", 80))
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

        self.detalle = tk.Frame(cuerpo, bg=config.FONDO, width=400)
        self.detalle.pack(side="left", fill="y", padx=(14, 0))
        self.detalle.pack_propagate(False)
        self._detalle_vacio()

    # ---------- Datos ----------
    def cargar(self):
        respuesta = self.controlador.datos_lista(self.filtro, self.tipo, self.texto_busqueda.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos
        self._pintar_filtros(datos["conteos"])
        self.tabla.delete(*self.tabla.get_children())
        for f in datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_donacion"]), values=(
                f["fecha"], f["donante"], f["tipo"], f["detalle"], tema.ESTADOS[f["estado"]][2]))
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

    def _elegir_tipo(self, evento):
        texto = self.lista_tipos.get()
        self.tipo = None if texto == TODOS else texto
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
        tk.Label(self.detalle, text="Selecciona una donación de la tabla\npara ver sus datos.", font=tema.f(10),
                 fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _pintar_detalle(self, d):
        self._limpiar_detalle()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior

        tk.Label(interior, text=d["titulo"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=280, justify="left").pack(anchor="w")
        pildora(interior, d["estado"]).pack(anchor="w", pady=(4, 8))
        if d["acciones"]:
            botones = tk.Frame(interior, bg=config.BLANCO)
            botones.pack(fill="x", pady=(0, 6))
            for clave, texto, estilo in d["acciones"]:
                boton_pequeno(botones, texto, lambda c=clave: self._accion(c, d), estilo).pack(side="left", padx=(0, 8))
        boton_pequeno(interior, "Editar datos del donante",
                      lambda: VentanaEditarDonante(self, self.controlador, d["id_donante"],
                                                   self._actualizar_detalle), "borde").pack(anchor="w", pady=(0, 6))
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

    # ---------- Acciones ----------
    def _accion(self, clave, d):
        if clave == "rechazar":
            VentanaMotivo(self, d["donante"],
                          lambda motivo: self.controlador.rechazar(d["id_donacion"], motivo), self.cargar,
                          titulo="Rechazar donación", encabezado="Rechazar la donación de",
                          pregunta="Motivo del rechazo (opcional)", boton="Rechazar",
                          nota="Máximo 100 caracteres. Queda en la bitácora.")
            return
        if clave == "asignar_coordinador":
            respuesta = self.controlador.coordinadores_disponibles()
            if not respuesta.ok:
                mostrar_respuesta(respuesta, self)
                return
            VentanaElegir(self, "Asignar coordinador", f"¿Quién recoge la donación de {d['donante']}?",
                          respuesta.datos, lambda i: self.controlador.asignar_coordinador(d["id_donacion"], i),
                          self._actualizar_detalle)
            return
        preguntas = {
            "confirmar": ("Confirmar", f"¿Confirmar la donación de {d['donante']}?", self.controlador.confirmar),
            "recogido": ("Recojo", "¿Ya se recogió esta donación?", self.controlador.marcar_recogido),
            "cancelar_recojo": ("Cancelar recojo", "¿Cancelar el recojo de esta donación?",
                                self.controlador.cancelar_recojo),
        }
        titulo, texto, accion = preguntas[clave]
        if not messagebox.askyesno(titulo, texto, parent=self):
            return
        mostrar_respuesta(accion(d["id_donacion"]), self)
        self.cargar()
        if self.id_seleccionado is not None:      # sigue en la lista: se actualiza su detalle
            self._al_seleccionar(None)

    def _actualizar_detalle(self):
        self.cargar()
        if self.id_seleccionado is not None:
            self._al_seleccionar(None)

    def _registrar(self):
        VentanaDonacion(self, self.controlador, self._despues_de_registrar)

    def _despues_de_registrar(self):
        self.filtro = "confirmada"
        self.id_seleccionado = None
        self.cargar()
