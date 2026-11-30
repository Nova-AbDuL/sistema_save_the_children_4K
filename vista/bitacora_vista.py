# Vista del módulo Bitácora del administrador
# Filtros, tabla y el detalle del movimiento elegido
# Es solo de lectura y solo dibuja, las reglas están en el controlador

import tkinter as tk
from tkinter import ttk

import config
from utilidades import tema
from utilidades.componentes import Tarjeta, boton_pequeno
from utilidades.widgets import mostrar_respuesta


class BitacoraVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filas = {}  # iid de la tabla a fila

        encabezado = tk.Frame(self, bg=config.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(24, 12))
        tk.Label(encabezado, text="Bitácora", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w")
        tk.Label(encabezado, text="Registro de lo que hicieron los usuarios en el sistema. Solo se puede consultar.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")

        self._armar_filtros()
        self._armar_cuerpo()
        self.cargar()

    def _armar_filtros(self):
        fila = tk.Frame(self, bg=config.FONDO)
        fila.pack(fill="x", padx=28)
        respuesta = self.controlador.opciones()
        usuarios, acciones = ([], []) if not respuesta.ok else (respuesta.datos["usuarios"], respuesta.datos["acciones"])
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)

        self.lista_usuario = ttk.Combobox(fila, values=usuarios, state="readonly", font=tema.f(9), width=18)
        self.lista_accion = ttk.Combobox(fila, values=acciones, state="readonly", font=tema.f(9), width=24)
        for lista, opciones in ((self.lista_usuario, usuarios), (self.lista_accion, acciones)):
            if opciones:
                lista.set(opciones[0])
            lista.pack(side="left", padx=(0, 8))
            lista.bind("<<ComboboxSelected>>", lambda e: self.cargar())

        self.caja_desde = self._caja(fila, "Desde")
        self.caja_hasta = self._caja(fila, "Hasta")
        self.caja_texto = self._caja(fila, "Buscar en el detalle", ancho=20)
        boton_pequeno(fila, "Filtrar", self.cargar).pack(side="left", padx=(4, 6))
        boton_pequeno(fila, "Limpiar", self._limpiar, "borde").pack(side="left")
        self.aviso = tk.Label(self, text="", font=tema.f(9), fg=config.GRIS, bg=config.FONDO)
        self.aviso.pack(anchor="w", padx=28, pady=(6, 0))

    def _caja(self, padre, titulo, ancho=11):
        marco = tk.Frame(padre, bg=config.FONDO)
        marco.pack(side="left", padx=(0, 8))
        tk.Label(marco, text=titulo + " (DD/MM/AAAA)" if titulo in ("Desde", "Hasta") else titulo,
                 font=tema.f(7), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
        caja = tk.Entry(marco, font=tema.f(10), width=ancho, bd=0, relief="flat", highlightthickness=1,
                        highlightbackground=config.GRIS_CLARO, highlightcolor=config.ROJO)
        caja.pack(ipady=4)
        caja.bind("<Return>", lambda e: self.cargar())
        return caja

    def _armar_cuerpo(self):
        cuerpo = tk.Frame(self, bg=config.FONDO)
        cuerpo.pack(fill="both", expand=True, padx=28, pady=10)
        izquierda = Tarjeta(cuerpo, relleno=10)
        izquierda.pack(side="left", fill="both", expand=True)
        columnas = (("fecha", "Fecha y hora", 130), ("usuario", "Usuario", 110), ("accion", "Acción", 150),
                    ("modulo", "Módulo", 100), ("detalle", "Detalle", 330))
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

        self.detalle = tk.Frame(cuerpo, bg=config.FONDO, width=300)
        self.detalle.pack(side="left", fill="y", padx=(14, 0))
        self.detalle.pack_propagate(False)
        self._detalle_vacio()

    def cargar(self):
        respuesta = self.controlador.datos_lista(self.lista_usuario.get(), self.lista_accion.get(),
                                                 self.caja_desde.get(), self.caja_hasta.get(), self.caja_texto.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self.tabla.delete(*self.tabla.get_children())
        self.filas = {}
        for f in respuesta.datos["filas"]:
            self.filas[str(f["id"])] = f
            self.tabla.insert("", "end", iid=str(f["id"]),
                              values=(f["fecha"], f["usuario"], f["accion"], f["modulo"], f["detalle"]))
        self.aviso.config(text=respuesta.datos["aviso"])
        self._detalle_vacio()

    def _limpiar(self):
        for caja in (self.caja_desde, self.caja_hasta, self.caja_texto):
            caja.delete(0, "end")
        for lista in (self.lista_usuario, self.lista_accion):
            valores = lista.cget("values")
            if valores:
                lista.set(valores[0])
        self.cargar()

    def _detalle_vacio(self):
        for widget in self.detalle.winfo_children():
            widget.destroy()
        tk.Label(self.detalle, text="Selecciona un movimiento\npara ver su detalle completo.", font=tema.f(10),
                 fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _al_seleccionar(self, evento):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        f = self.filas[seleccion[0]]
        for widget in self.detalle.winfo_children():
            widget.destroy()
        tarjeta = Tarjeta(self.detalle, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        for titulo, valor in (("Fecha y hora", f["fecha"]), ("Usuario", f["usuario"]), ("Acción", f["accion"]),
                              ("Módulo", f["modulo"]), ("Detalle", f["detalle"])):
            tk.Label(tarjeta.interior, text=titulo, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO,
                     anchor="w").pack(fill="x", pady=(8, 0))
            tk.Label(tarjeta.interior, text=valor, font=tema.f(10), fg=config.NEGRO, bg=config.BLANCO, anchor="w",
                     wraplength=250, justify="left").pack(fill="x")
        # Qué campos cambiaron, si el movimiento los guardó
        respuesta = self.controlador.cambios(f["id"])
        if respuesta.ok and respuesta.datos:
            tk.Label(tarjeta.interior, text="Cambios", font=tema.f(9, "bold"), fg=config.ROJO,
                     bg=config.BLANCO, anchor="w").pack(fill="x", pady=(14, 0))
            for campo, cambio in respuesta.datos:
                tk.Label(tarjeta.interior, text=campo, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO,
                         anchor="w").pack(fill="x", pady=(6, 0))
                tk.Label(tarjeta.interior, text=cambio, font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO,
                         anchor="w", wraplength=250, justify="left").pack(fill="x")
