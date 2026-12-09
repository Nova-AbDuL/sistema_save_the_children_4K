# VISTA del módulo "Reportes" del administrador: se elige el reporte, el período (opcional),
# se ve la tabla con su resumen y se puede guardar como archivo CSV. Solo dibuja.

import tkinter as tk
from tkinter import filedialog, ttk

import config
from utilidades import tema
from utilidades.componentes import Tarjeta, boton_pequeno
from utilidades.graficos import Grafico
from utilidades.widgets import mostrar_respuesta


class ReportesVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.clave = controlador.lista()[0][0]
        self.botones = {}

        encabezado = tk.Frame(self, bg=config.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(24, 12))
        tk.Label(encabezado, text="Reportes", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w")
        tk.Label(encabezado, text="Elige un reporte y, si quieres, un período. Se puede guardar como archivo CSV.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")

        fila = tk.Frame(self, bg=config.FONDO)
        fila.pack(fill="x", padx=28)
        for clave, nombre, _, _ in controlador.lista():
            boton = tk.Label(fila, text=nombre, font=tema.f(9, "bold"), padx=14, pady=6, cursor="hand2")
            boton.pack(side="left", padx=(0, 6))
            boton.bind("<Button-1>", lambda e, c=clave: self._elegir(c))
            self.botones[clave] = boton
        self.descripcion = tk.Label(self, text="", font=tema.f(9), fg=config.GRIS, bg=config.FONDO)
        self.descripcion.pack(anchor="w", padx=28, pady=(8, 0))

        periodo = tk.Frame(self, bg=config.FONDO)
        periodo.pack(fill="x", padx=28, pady=(6, 0))
        self.caja_desde = self._caja(periodo, "Desde (DD/MM/AAAA)")
        self.caja_hasta = self._caja(periodo, "Hasta (DD/MM/AAAA)")
        boton_pequeno(periodo, "Generar", self.generar).pack(side="left", padx=(4, 6), pady=(14, 0))
        boton_pequeno(periodo, "Limpiar período", self._limpiar, "borde").pack(side="left", pady=(14, 0))
        boton_pequeno(periodo, "Guardar como CSV", self._exportar, "borde").pack(side="right", pady=(14, 0))

        # Gráfico (solo los reportes que lo traen; para los demás se oculta)
        self.grafico = Grafico(self, alto=270)
        self.grafico_visible = False

        tarjeta = Tarjeta(self, relleno=10)
        tarjeta.pack(fill="both", expand=True, padx=28, pady=(12, 0))
        self.tarjeta = tarjeta
        self.tabla = ttk.Treeview(tarjeta.interior, show="headings", selectmode="browse")
        barra = ttk.Scrollbar(tarjeta.interior, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)
        self.resumen = tk.Label(self, text="", font=tema.f(11, "bold"), fg=config.NEGRO, bg=config.FONDO,
                                anchor="w", justify="left")
        self.resumen.pack(fill="x", padx=28, pady=(10, 18))
        self._elegir(self.clave)

    def _caja(self, padre, titulo):
        marco = tk.Frame(padre, bg=config.FONDO)
        marco.pack(side="left", padx=(0, 8))
        tk.Label(marco, text=titulo, font=tema.f(7), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")
        caja = tk.Entry(marco, font=tema.f(10), width=14, bd=0, relief="flat", highlightthickness=1,
                        highlightbackground=config.GRIS_CLARO, highlightcolor=config.ROJO)
        caja.pack(ipady=4)
        caja.bind("<Return>", lambda e: self.generar())
        return caja

    def _elegir(self, clave):
        self.clave = clave
        for c, boton in self.botones.items():
            activo = c == clave
            boton.config(bg=config.ROJO if activo else config.BLANCO, fg=config.BLANCO if activo else config.GRIS)
        for c, nombre, para_que, fecha in self.controlador.lista():
            if c == clave:
                self.descripcion.config(text=f"{para_que} El período filtra por la {fecha}.")
        self.generar()

    def _limpiar(self):
        self.caja_desde.delete(0, "end")
        self.caja_hasta.delete(0, "end")
        self.generar()

    def generar(self):
        respuesta = self.controlador.generar(self.clave, self.caja_desde.get(), self.caja_hasta.get())
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        d = respuesta.datos
        columnas = d["columnas"]
        self.tabla.delete(*self.tabla.get_children())
        self.tabla.configure(columns=[str(i) for i in range(len(columnas))])
        for i, (titulo, ancho, alineacion) in enumerate(columnas):
            self.tabla.heading(str(i), text=titulo)
            self.tabla.column(str(i), width=ancho, anchor=alineacion)
        for fila in d["filas"]:
            self.tabla.insert("", "end", values=fila)
        self.resumen.config(text=d["resumen"])
        self._mostrar_grafico(d.get("grafico"))

    def _mostrar_grafico(self, spec):
        if spec:
            if not self.grafico_visible:
                self.grafico.pack(fill="x", padx=28, pady=(12, 0), before=self.tarjeta)
                self.grafico_visible = True
            self.grafico.mostrar(spec)
        elif self.grafico_visible:
            self.grafico.pack_forget()
            self.grafico_visible = False

    def _exportar(self):
        ruta = filedialog.asksaveasfilename(parent=self, title="Guardar reporte", defaultextension=".csv",
                                            initialfile=self.controlador.nombre_sugerido(self.clave),
                                            filetypes=[("Archivo CSV", "*.csv")])
        if not ruta:        # canceló
            return
        mostrar_respuesta(self.controlador.exportar(self.clave, self.caja_desde.get(), self.caja_hasta.get(), ruta),
                          self)
