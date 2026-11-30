# Vista del módulo Asistencia del administrador
# - Arriba el aviso de voluntarios que llegaron al límite de faltas
# - A la izquierda las actividades en curso o finalizadas
# - A la derecha la hoja de asistencia con un renglón por cada voluntario
# Solo dibuja, las reglas están en el controlador

import tkinter as tk
from tkinter import messagebox, ttk

import config
from utilidades import tema
from utilidades.componentes import Tarjeta, ZonaDesplazable, boton_pequeno, pildora
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_voluntario import VentanaMotivo


class FilaAsistencia(tk.Frame):
    """Un renglón de la hoja con nombre, estado, hora de entrada, hora de salida y observación"""

    def __init__(self, padre, datos, textos_estado, editable, hora_inicio, hora_fin):
        super().__init__(padre, bg=config.BLANCO)
        self.id_postulacion = datos["id_postulacion"]
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        self.editable = editable

        fila = tk.Frame(self, bg=config.BLANCO)
        fila.pack(fill="x", pady=(6, 0))
        nombre = tk.Frame(fila, bg=config.BLANCO, width=190, height=30)
        nombre.pack(side="left")
        nombre.pack_propagate(False)
        texto = datos["nombre"] + (f"  ({datos['faltas']} faltas)" if datos["faltas"] else "")
        tk.Label(nombre, text=texto, font=tema.f(9, "bold" if datos["faltas"] else "normal"),
                 fg=config.ROJO if datos["faltas"] else config.NEGRO, bg=config.BLANCO, anchor="w",
                 wraplength=185, justify="left").pack(fill="both", expand=True)

        self.estado = ttk.Combobox(fila, values=textos_estado, state="readonly", font=tema.f(9), width=11)
        self.estado.set(datos["estado"])
        self.estado.pack(side="left", padx=(0, 8))
        self.estado.bind("<<ComboboxSelected>>", self._al_cambiar_estado)

        self.entrada = self._caja(fila, 6)
        self.salida = self._caja(fila, 6)
        self.observacion = self._caja(fila, 26)
        self.entrada.insert(0, datos["entrada"])
        self.salida.insert(0, datos["salida"])
        self.observacion.insert(0, datos["observacion"])

        self.mensaje = tk.Label(self, text="", font=tema.f(8), fg=config.ROJO, bg=config.BLANCO, anchor="w")
        self.mensaje.pack(fill="x")
        tk.Frame(self, height=1, bg=config.GRIS_CLARO).pack(fill="x", pady=(4, 0))
        self._ajustar_horas()
        if not editable:
            self.estado.config(state="disabled")
            for caja in (self.entrada, self.salida, self.observacion):
                caja.config(state="disabled")

    def _caja(self, padre, ancho):
        caja = tk.Entry(padre, font=tema.f(9), width=ancho, bd=0, relief="flat", highlightthickness=1,
                        highlightbackground=config.GRIS_CLARO, highlightcolor=config.ROJO)
        caja.pack(side="left", padx=(0, 8), ipady=4)
        return caja

    def _ajustar_horas(self):
        """Las horas solo se usan si está presente"""
        habilitar = "normal" if self.estado.get() == "Presente" and self.editable else "disabled"
        self.entrada.config(state=habilitar)
        self.salida.config(state=habilitar)

    def _al_cambiar_estado(self, evento):
        self.sin_error()
        if self.estado.get() == "Presente":
            self._ajustar_horas()
            # Se proponen las horas programadas y el administrador corrige a quien llegó tarde o se fue antes
            for caja, valor in ((self.entrada, self.hora_inicio), (self.salida, self.hora_fin)):
                if caja.get().strip() == "":
                    caja.insert(0, valor)
        else:
            for caja in (self.entrada, self.salida):
                caja.config(state="normal")
                caja.delete(0, "end")
            self._ajustar_horas()

    def poner_presente(self):
        """Para el botón Todos presentes, solo a quienes aún no tienen estado"""
        if self.editable and self.estado.get() == "":
            self.estado.set("Presente")
            self._al_cambiar_estado(None)

    def valores(self):
        return {"id_postulacion": self.id_postulacion, "estado": self.estado.get(),
                "entrada": self.entrada.get(), "salida": self.salida.get(),
                "observacion": self.observacion.get()}

    def error(self, texto):
        self.mensaje.config(text=texto)

    def sin_error(self):
        self.mensaje.config(text="")


class AsistenciaVista(tk.Frame):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre, bg=config.FONDO)
        self.controlador = controlador
        self.filtro = "en_curso"
        self.id_seleccionado = None
        self.hoja = None  # datos de la hoja que se muestra
        self.filas = {}  # id_postulacion a FilaAsistencia
        self.botones_filtro = {}

        tk.Label(self, text="Asistencia", font=tema.f(20, "bold"), fg=config.NEGRO,
                 bg=config.FONDO).pack(anchor="w", padx=28, pady=(24, 0))
        tk.Label(self, text="Marca quién asistió a cada actividad en curso, con su hora de entrada y de salida.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w", padx=28, pady=(0, 8))

        self.zona_avisos = tk.Frame(self, bg=config.FONDO)
        self.zona_avisos.pack(fill="x", padx=28)
        self._armar_filtros()
        self._armar_cuerpo()
        self.cargar()

    # armado
    def _armar_filtros(self):
        fila = tk.Frame(self, bg=config.FONDO)
        fila.pack(fill="x", padx=28, pady=(8, 0))
        for clave, texto in self.controlador.filtros():
            boton = tk.Label(fila, text=texto, font=tema.f(9, "bold"), padx=14, pady=6, cursor="hand2")
            boton.pack(side="left", padx=(0, 6))
            boton.bind("<Button-1>", lambda e, c=clave: self._elegir_filtro(c))
            self.botones_filtro[clave] = (boton, texto)

    def _armar_cuerpo(self):
        cuerpo = tk.Frame(self, bg=config.FONDO)
        cuerpo.pack(fill="both", expand=True, padx=28, pady=12)

        izquierda = Tarjeta(cuerpo, relleno=10)
        izquierda.pack(side="left", fill="y")
        self.tabla = ttk.Treeview(izquierda.interior, columns=("actividad", "fecha", "marcados"), show="headings",
                                  selectmode="browse", height=12)
        for clave, titulo, ancho in (("actividad", "Actividad", 150), ("fecha", "Fecha", 85), ("marcados", "Marcados", 105)):
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        self.tabla.pack(fill="y", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar)

        self.derecha = tk.Frame(cuerpo, bg=config.FONDO)
        self.derecha.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self._hoja_vacia()

    # datos
    def cargar(self):
        self._pintar_avisos()
        respuesta = self.controlador.datos_lista(self.filtro)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        datos = respuesta.datos
        for clave, (boton, texto) in self.botones_filtro.items():
            activo = clave == self.filtro
            boton.config(text=f"{texto} ({datos['conteos'].get(clave, 0)})",
                         bg=config.ROJO if activo else config.BLANCO, fg=config.BLANCO if activo else config.GRIS)
        self.tabla.delete(*self.tabla.get_children())
        for f in datos["filas"]:
            self.tabla.insert("", "end", iid=str(f["id_actividad"]), values=(
                f["nombre"], f["fecha"], ("✔ " if f["completa"] else "") + f["marcados"].replace(" marcados", "")))
        if self.id_seleccionado is not None and self.tabla.exists(str(self.id_seleccionado)):
            self.tabla.selection_set(str(self.id_seleccionado))
            self._mostrar_hoja(self.id_seleccionado)
        else:
            self.id_seleccionado = None
            self._hoja_vacia()

    def _elegir_filtro(self, clave):
        self.filtro = clave
        self.id_seleccionado = None
        self.cargar()

    def _al_seleccionar(self, evento):
        seleccion = self.tabla.selection()
        if seleccion and int(seleccion[0]) != self.id_seleccionado:
            self.id_seleccionado = int(seleccion[0])
            self._mostrar_hoja(self.id_seleccionado)

    # avisos de faltas
    def _pintar_avisos(self):
        for widget in self.zona_avisos.winfo_children():
            widget.destroy()
        respuesta = self.controlador.datos_avisos()
        if not respuesta.ok or not respuesta.datos["filas"]:
            return
        limite = respuesta.datos["limite"]
        caja = tk.Frame(self.zona_avisos, bg=tema.AMARILLO, highlightthickness=1, highlightbackground=tema.AMARILLO_BORDE)
        caja.pack(fill="x", pady=(0, 6))
        tk.Label(caja, text=f"Faltas sin justificar: estos voluntarios llegaron a {limite} faltas. Decide qué hacer con cada uno.",
                 font=tema.f(9, "bold"), fg=tema.AMARILLO_TEXTO, bg=tema.AMARILLO, anchor="w").pack(fill="x", padx=12, pady=(8, 2))
        for v in respuesta.datos["filas"]:
            fila = tk.Frame(caja, bg=tema.AMARILLO)
            fila.pack(fill="x", padx=12, pady=3)
            tk.Label(fila, text=f"{v['nombre']} - CI {v['cedula']} - {v['faltas']} faltas", font=tema.f(9),
                     fg=config.NEGRO, bg=tema.AMARILLO).pack(side="left")
            boton_pequeno(fila, "Reactivar", lambda v=v: self._reiniciar(v), "borde").pack(side="right")
            boton_pequeno(fila, "Dar de baja", lambda v=v: self._baja(v)).pack(side="right", padx=(0, 8))
        tk.Frame(caja, height=4, bg=tema.AMARILLO).pack()

    def _baja(self, v):
        if not messagebox.askyesno("Dar de baja", f"¿Dar de baja a {v['nombre']}?\n\nSu cuenta quedará desactivada "
                                   "y pasará a \"inactivo\". Queda en la bitácora.", parent=self):
            return
        mostrar_respuesta(self.controlador.dar_de_baja(v["id_voluntario"]), self)
        self.cargar()

    def _reiniciar(self, v):
        VentanaMotivo(self, v["nombre"], lambda motivo: self.controlador.reiniciar_faltas(v["id_voluntario"], motivo),
                      self.cargar, titulo="Reactivar voluntario", encabezado="Reactivar a",
                      pregunta="¿Por qué se le da otra oportunidad?", boton="Reactivar",
                      nota="Obligatorio (mínimo 5 caracteres). Sus faltas se anulan pero siguen en el historial; queda en la bitácora.")

    # hoja de asistencia
    def _limpiar_derecha(self):
        for widget in self.derecha.winfo_children():
            widget.destroy()
        self.filas = {}

    def _hoja_vacia(self):
        self._limpiar_derecha()
        self.hoja = None
        tk.Label(self.derecha, text="Selecciona una actividad de la lista\npara marcar o ver su asistencia.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO, justify="left").pack(anchor="nw", pady=10)

    def _mostrar_hoja(self, id_actividad):
        respuesta = self.controlador.datos_hoja(id_actividad)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self._limpiar_derecha()
        d = self.hoja = respuesta.datos
        tarjeta = Tarjeta(self.derecha, relleno=14)
        tarjeta.pack(fill="both", expand=True)
        interior = tarjeta.interior

        arriba = tk.Frame(interior, bg=config.BLANCO)
        arriba.pack(fill="x")
        titulo = tk.Frame(arriba, bg=config.BLANCO)
        titulo.pack(side="left")
        tk.Label(titulo, text=d["nombre"], font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
        tk.Label(titulo, text=d["fecha_texto"] + "  ·  " + d["horario"], font=tema.f(9), fg=config.GRIS,
                 bg=config.BLANCO).pack(anchor="w")
        if d["editable"]:
            boton_pequeno(arriba, "Guardar asistencia", self._guardar).pack(side="right")
            boton_pequeno(arriba, "Todos presentes", self._todos_presentes, "borde").pack(side="right", padx=(0, 8))
        else:
            pildora(arriba, d["estado"]).pack(side="right")

        if not d["filas"]:
            tk.Label(interior, text="Esta actividad no tiene voluntarios aceptados.", font=tema.f(10), fg=config.GRIS,
                     bg=config.BLANCO).pack(anchor="w", pady=14)
            return
        if d["editable"]:
            tk.Label(interior, text="Presente: escribe la entrada (y la salida cuando termine). Justificada: escribe el motivo. "
                                    "Ausente suma una falta.", font=tema.f(8), fg=config.GRIS, bg=config.BLANCO,
                     wraplength=640, justify="left").pack(anchor="w", pady=(8, 0))

        encabezados = tk.Frame(interior, bg=config.BLANCO)
        encabezados.pack(fill="x", pady=(10, 0))
        for texto, ancho in (("VOLUNTARIO", 190), ("ESTADO", 105), ("ENTRADA", 62), ("SALIDA", 62), ("OBSERVACIÓN", 200)):
            marco = tk.Frame(encabezados, bg=config.BLANCO, width=ancho, height=16)
            marco.pack(side="left", padx=(0, 4))
            marco.pack_propagate(False)
            tk.Label(marco, text=texto, font=tema.f(7, "bold"), fg=config.GRIS, bg=config.BLANCO, anchor="w").pack(fill="x")
        zona = ZonaDesplazable(interior)
        zona.pack(fill="both", expand=True)
        textos = self.controlador.textos_estado()
        for f in d["filas"]:
            fila = FilaAsistencia(zona.interior, f, textos, d["editable"], d["hora_inicio"], d["hora_fin"])
            fila.pack(fill="x")
            self.filas[f["id_postulacion"]] = fila

    def _todos_presentes(self):
        for fila in self.filas.values():
            fila.poner_presente()

    def _guardar(self):
        for fila in self.filas.values():
            fila.sin_error()
        respuesta = self.controlador.guardar(self.hoja["id_actividad"], [f.valores() for f in self.filas.values()])
        for id_postulacion, mensaje in respuesta.errores.items():
            self.filas[id_postulacion].error(mensaje)
        mostrar_respuesta(respuesta, self)
        if respuesta.ok:
            self.cargar()
