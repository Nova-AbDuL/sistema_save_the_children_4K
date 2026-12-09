# Piezas de pantalla que se usan en varias vistas:
# campos con línea inferior, listas desplegables, botones y zona con scroll.

import calendar
import os
from datetime import date, datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import config

try:                       # calendario desplegable (pip install tkcalendar)
    from tkcalendar import Calendar
except ImportError:        # sin tkcalendar se usan listas de día, mes y año
    Calendar = None


def mostrar_respuesta(respuesta, padre):
    """Muestra el mensaje de una Respuesta con el ícono que corresponde."""
    if respuesta.tipo == "error":
        messagebox.showerror(respuesta.titulo, respuesta.mensaje, parent=padre)
    elif respuesta.tipo == "info":
        messagebox.showinfo(respuesta.titulo, respuesta.mensaje, parent=padre)
    else:
        messagebox.showwarning(respuesta.titulo, respuesta.mensaje, parent=padre)


def centrar_ventana(ventana, ancho, alto):
    """Pone la ventana en el centro de la pantalla. Si la pantalla es más chica
    que el tamaño pedido, se ajusta para que entre."""
    ancho = min(ancho, ventana.winfo_screenwidth() - 40)
    alto = min(alto, ventana.winfo_screenheight() - 80)
    x = (ventana.winfo_screenwidth() - ancho) // 2
    y = (ventana.winfo_screenheight() - alto) // 2
    ventana.geometry(f"{ancho}x{alto}+{x}+{max(y - 20, 0)}")


class _CampoBase(tk.Frame):
    """Parte común de los campos: título arriba y mensaje de error abajo."""

    def __init__(self, padre, titulo, margen):
        super().__init__(padre, bg=config.BLANCO)
        tk.Label(self, text=titulo, font=(config.FUENTE, 8, "bold"), fg=config.GRIS,
                 bg=config.BLANCO, anchor="w").pack(fill="x", pady=(14, 0))
        self.cuerpo = tk.Frame(self, bg=config.BLANCO)
        self.cuerpo.pack(fill="x")
        self.mensaje = tk.Label(self, text="", font=(config.FUENTE, 8), fg=config.ROJO,
                                bg=config.BLANCO, anchor="w", justify="left", wraplength=150)
        self.mensaje.pack(fill="x", pady=(3, 0))
        # El texto del error se corta según el ancho real del campo
        self.bind("<Configure>", lambda e: self.mensaje.config(wraplength=max(e.width - 4, 60)))
        self.con_error = False
        if margen is not None:
            self.pack(fill="x", padx=margen)

    def error(self, texto):
        """Muestra el mensaje en rojo y marca el campo."""
        self.con_error = True
        self.mensaje.config(text=texto)
        self._pintar()

    def sin_error(self):
        self.con_error = False
        self.mensaje.config(text="")
        self._pintar()

    def _pintar(self):
        pass


class CampoLinea(_CampoBase):
    """Campo de texto con el título arriba y solo una línea abajo.
    La línea es negra al escribir y roja si hay un error.
    oculto=True (contraseñas) agrega "Mostrar" para ver lo escrito.
    margen: espacio a los lados. Si es None, quien lo crea lo acomoda (.pack o .grid)."""

    def __init__(self, padre, titulo, oculto=False, margen=0):
        super().__init__(padre, titulo, margen)
        fila = tk.Frame(self.cuerpo, bg=config.BLANCO)
        fila.pack(fill="x")

        self.entrada = tk.Entry(fila, font=(config.FUENTE, 12), bd=0, relief="flat", width=10,
                                highlightthickness=0, bg=config.BLANCO, fg=config.NEGRO,
                                insertbackground=config.NEGRO)
        if oculto:
            self.entrada.config(show="•")
            ver = tk.Label(fila, text="Mostrar", font=(config.FUENTE, 9), fg=config.ROJO,
                           bg=config.BLANCO, cursor="hand2")
            ver.pack(side="right")  # se empaqueta primero para que no lo tape el Entry

            def alternar(evento):
                if self.entrada.cget("show") == "":
                    self.entrada.config(show="•")
                    ver.config(text="Mostrar")
                else:
                    self.entrada.config(show="")
                    ver.config(text="Ocultar")
            ver.bind("<Button-1>", alternar)
        self.entrada.pack(side="left", fill="x", expand=True, ipady=6)

        self.linea = tk.Frame(self.cuerpo, height=2, bg=config.GRIS_CLARO)
        self.linea.pack(fill="x")
        self.enfocado = False
        self.entrada.bind("<FocusIn>", self._al_enfocar, add="+")
        self.entrada.bind("<FocusOut>", self._al_desenfocar, add="+")

    def _al_enfocar(self, evento):
        self.enfocado = True
        self._pintar()

    def _al_desenfocar(self, evento):
        self.enfocado = False
        self._pintar()

    def _pintar(self):
        if self.con_error:
            self.linea.config(bg=config.ROJO)
        elif self.enfocado:
            self.linea.config(bg=config.NEGRO)
        else:
            self.linea.config(bg=config.GRIS_CLARO)

    # Métodos cortos para usar el campo desde las vistas
    def get(self):
        return self.entrada.get()

    def limpiar(self):
        self.entrada.delete(0, "end")

    def enfocar(self):
        self.entrada.focus_set()

    def enlazar(self, evento, funcion):
        """Equivale a entrada.bind(evento, funcion) sin borrar lo que ya tenga."""
        self.entrada.bind(evento, funcion, add="+")


class CampoArchivo(_CampoBase):
    """Para elegir un archivo del computador: título, nombre del archivo elegido y el enlace
    "Elegir archivo". No revisa el archivo: al elegirlo llama a al_elegir(ruta) para que
    quien lo creó le pregunte al controlador."""

    def __init__(self, padre, titulo, al_elegir=None, margen=0):
        super().__init__(padre, titulo, margen)
        self.ruta = ""
        self.al_elegir = al_elegir
        fila = tk.Frame(self.cuerpo, bg=config.BLANCO)
        fila.pack(fill="x", pady=(6, 0))
        elegir = tk.Label(fila, text="Elegir archivo", font=(config.FUENTE, 9, "bold"), fg=config.ROJO,
                          bg=config.BLANCO, cursor="hand2")
        elegir.pack(side="right")
        elegir.bind("<Button-1>", lambda e: self._elegir())
        self.nombre = tk.Label(fila, text="Ningún archivo elegido", font=(config.FUENTE, 10), fg=config.GRIS,
                               bg=config.BLANCO, anchor="w")
        self.nombre.pack(side="left", fill="x", expand=True)
        self.linea = tk.Frame(self.cuerpo, height=2, bg=config.GRIS_CLARO)
        self.linea.pack(fill="x", pady=(6, 0))

    def _elegir(self):
        ruta = filedialog.askopenfilename(parent=self, title="Elegir documento",
                                          filetypes=[("PDF o imagen", "*.pdf *.jpg *.jpeg *.png")])
        if not ruta:
            return
        self.ruta = ruta
        self.nombre.config(text=os.path.basename(ruta), fg=config.NEGRO)
        if self.al_elegir:
            self.al_elegir(ruta)

    def _pintar(self):
        self.linea.config(bg=config.ROJO if self.con_error else config.GRIS_CLARO)

    def get(self):
        return self.ruta

    def enfocar(self):
        pass


class CampoLista(_CampoBase):
    """Lista desplegable (solo se puede elegir de las opciones) con título y error."""

    def __init__(self, padre, titulo, opciones, margen=0):
        super().__init__(padre, titulo, margen)
        self.lista = ttk.Combobox(self.cuerpo, values=opciones, state="readonly",
                                  font=(config.FUENTE, 11), width=8)
        self.lista.pack(fill="x", pady=(4, 0))

    def get(self):
        return self.lista.get()

    def limpiar(self):
        self.lista.set("")

    def enfocar(self):
        self.lista.focus_set()

    def enlazar(self, evento, funcion):
        # En las listas el evento que importa es cuando eligen una opción
        if evento == "<KeyRelease>":
            evento = "<<ComboboxSelected>>"
        self.lista.bind(evento, funcion, add="+")


class CampoHora(CampoLista):
    """Lista de horas (HH:MM) para elegir, sin escribir. El controlador dice cuáles se ofrecen:
    opciones(lista) cambia la lista y borra lo elegido si ya no está permitido."""

    def opciones(self, horas):
        self.lista.config(values=horas)
        if self.lista.get() not in horas:
            self.lista.set("")

    def poner(self, valor):
        self.lista.set(valor)


MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
         "Octubre", "Noviembre", "Diciembre"]


class CampoFechaLista(_CampoBase):
    """Fecha con tres listas (día, mes y año), sin escribir. get() devuelve "DD/MM/AAAA" cuando las tres
    están elegidas y "" si falta alguna. Sirve para fechas lejanas, como la de nacimiento."""

    def __init__(self, padre, titulo, anio_min, anio_max, margen=0):
        super().__init__(padre, titulo, margen)
        fila = tk.Frame(self.cuerpo, bg=config.BLANCO)
        fila.pack(fill="x", pady=(4, 0))
        fuente = (config.FUENTE, 11)
        self.dia = ttk.Combobox(fila, values=[f"{d:02d}" for d in range(1, 32)], state="readonly", width=4,
                                font=fuente)
        self.mes = ttk.Combobox(fila, values=MESES, state="readonly", width=11, font=fuente)
        self.anio = ttk.Combobox(fila, values=[str(a) for a in range(anio_max, anio_min - 1, -1)],
                                 state="readonly", width=6, font=fuente)
        self.dia.pack(side="left")
        self.mes.pack(side="left", padx=6)
        self.anio.pack(side="left")
        self.mes.bind("<<ComboboxSelected>>", self._ajustar_dias, add="+")
        self.anio.bind("<<ComboboxSelected>>", self._ajustar_dias, add="+")

    def _ajustar_dias(self, evento=None):
        """Febrero y los meses de 30 días no ofrecen días que no existen."""
        mes = MESES.index(self.mes.get()) + 1 if self.mes.get() in MESES else 1
        anio = int(self.anio.get()) if self.anio.get() else 2000     # 2000 fue bisiesto
        ultimo = calendar.monthrange(anio, mes)[1]
        self.dia.config(values=[f"{d:02d}" for d in range(1, ultimo + 1)])
        if self.dia.get() and int(self.dia.get()) > ultimo:
            self.dia.set(f"{ultimo:02d}")

    def get(self):
        if not (self.dia.get() and self.mes.get() and self.anio.get()):
            return ""
        return f"{self.dia.get()}/{MESES.index(self.mes.get()) + 1:02d}/{self.anio.get()}"

    def poner(self, valor):
        try:
            d = datetime.strptime(valor, "%d/%m/%Y")
        except ValueError:
            self.limpiar()
            return
        self.mes.set(MESES[d.month - 1])
        self.anio.set(str(d.year))
        self._ajustar_dias()
        self.dia.set(f"{d.day:02d}")

    def limpiar(self):
        for lista in (self.dia, self.mes, self.anio):
            lista.set("")

    def enfocar(self):
        self.dia.focus_set()

    def enlazar(self, evento, funcion):
        # Lo que importa es cuando eligen un valor; salir del campo no dice nada
        if evento in ("<KeyRelease>", "<<ComboboxSelected>>"):
            for lista in (self.dia, self.mes, self.anio):
                lista.bind("<<ComboboxSelected>>", funcion, add="+")


class CampoFecha(_CampoBase):
    """Fecha con calendario desplegable, sin escribir. Los días fuera del rango (minimo a maximo, que son
    date) no se pueden elegir. get() devuelve "DD/MM/AAAA" o "" si no hay fecha elegida.
    Si tkcalendar no está instalado, usa tres listas (día, mes y año)."""

    def __init__(self, padre, titulo, minimo, maximo, margen=0):
        super().__init__(padre, titulo, margen)
        self.minimo, self.maximo = minimo, maximo
        self.valor = ""
        self.funciones = []
        self.alternativa = None
        if Calendar is None:
            self.alternativa = CampoFechaLista(self.cuerpo, "", minimo.year, maximo.year, margen=0)
            self.alternativa.pack(fill="x")
            return
        fila = tk.Frame(self.cuerpo, bg=config.BLANCO)
        fila.pack(fill="x")
        elegir = tk.Label(fila, text="Elegir fecha", font=(config.FUENTE, 9, "bold"), fg=config.ROJO,
                          bg=config.BLANCO, cursor="hand2")
        elegir.pack(side="right")
        self.texto = tk.Label(fila, text="Ninguna fecha elegida", font=(config.FUENTE, 11), fg=config.GRIS,
                              bg=config.BLANCO, anchor="w", cursor="hand2")
        self.texto.pack(side="left", fill="x", expand=True, ipady=6)
        for pieza in (elegir, self.texto):
            pieza.bind("<Button-1>", lambda e: self._abrir())
        self.linea = tk.Frame(self.cuerpo, height=2, bg=config.GRIS_CLARO)
        self.linea.pack(fill="x")

    # ---------- calendario ----------
    def _abrir(self):
        ventana = tk.Toplevel(self, bg=config.BLANCO)
        ventana.title("Elegir fecha")
        ventana.resizable(False, False)
        ventana.transient(self.winfo_toplevel())
        ventana.geometry(f"+{self.winfo_rootx()}+{self.winfo_rooty() + self.winfo_height()}")
        inicial = self.minimo
        if self.valor:
            inicial = datetime.strptime(self.valor, "%d/%m/%Y").date()
        elif self.minimo <= date.today() <= self.maximo:
            inicial = date.today()
        opciones = dict(selectmode="day", mindate=self.minimo, maxdate=self.maximo, date_pattern="dd/mm/yyyy",
                        firstweekday="monday", year=inicial.year, month=inicial.month, day=inicial.day)
        try:
            calendario = Calendar(ventana, locale="es_ES", **opciones)
        except Exception:               # si el idioma no está disponible se usa el predeterminado
            calendario = Calendar(ventana, **opciones)
        calendario.pack(padx=10, pady=10)

        def elegir(evento=None):
            self._poner_texto(calendario.get_date())
            ventana.destroy()
            for funcion in self.funciones:
                funcion(None)
        calendario.bind("<<CalendarSelected>>", elegir)
        try:
            ventana.wait_visibility()
            ventana.grab_set()
        except tk.TclError:
            pass

    def _poner_texto(self, texto):
        self.valor = texto
        self.texto.config(text=texto or "Ninguna fecha elegida", fg=config.NEGRO if texto else config.GRIS)

    def _pintar(self):
        if self.alternativa is None:
            self.linea.config(bg=config.ROJO if self.con_error else config.GRIS_CLARO)

    # ---------- igual que los otros campos ----------
    def get(self):
        return self.alternativa.get() if self.alternativa else self.valor

    def poner(self, valor):
        """Escribe una fecha DD/MM/AAAA. Si está fuera del rango permitido, deja el campo vacío."""
        try:
            fecha = datetime.strptime(valor, "%d/%m/%Y").date()
        except ValueError:
            fecha = None
        if fecha is not None and not (self.minimo <= fecha <= self.maximo):
            fecha = None
        texto = fecha.strftime("%d/%m/%Y") if fecha else ""
        if self.alternativa:
            self.alternativa.poner(texto)
        else:
            self._poner_texto(texto)

    def limpiar(self):
        self.poner("")

    def enfocar(self):
        pass

    def enlazar(self, evento, funcion):
        if evento not in ("<KeyRelease>", "<<ComboboxSelected>>"):
            return
        if self.alternativa:
            self.alternativa.enlazar(evento, funcion)
        else:
            self.funciones.append(funcion)


class CampoTexto(_CampoBase):
    """Cuadro de texto de varias líneas (para descripciones) con título y error.
    Tiene los mismos métodos que los otros campos (get, limpiar, enlazar...)."""

    def __init__(self, padre, titulo, alto=3, margen=0):
        super().__init__(padre, titulo, margen)
        self.texto = tk.Text(self.cuerpo, height=alto, wrap="word", font=(config.FUENTE, 11), bd=0,
                             relief="flat", highlightthickness=1, highlightbackground=config.GRIS_CLARO,
                             highlightcolor=config.NEGRO, padx=6, pady=6, bg=config.BLANCO, fg=config.NEGRO,
                             insertbackground=config.NEGRO)
        self.texto.pack(fill="x", pady=(6, 0))

    def _pintar(self):
        self.texto.config(highlightbackground=config.ROJO if self.con_error else config.GRIS_CLARO,
                          highlightcolor=config.ROJO if self.con_error else config.NEGRO)

    def get(self):
        return self.texto.get("1.0", "end").strip()

    def poner(self, valor):
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", valor)

    def limpiar(self):
        self.texto.delete("1.0", "end")

    def enfocar(self):
        self.texto.focus_set()

    def enlazar(self, evento, funcion):
        self.texto.bind(evento, funcion, add="+")


def boton(padre, texto, comando, estilo="rojo", pady=(10, 0), margen=40):
    """Crea un botón ancho. Estilos: "rojo" (relleno rojo), "borde" (solo contorno rojo)
    y "oscuro" (relleno negro). Cambia de color al pasar el mouse."""
    if estilo == "rojo":
        fondo, letra, encima = config.ROJO, config.BLANCO, config.ROJO_OSCURO
        borde = config.ROJO
    elif estilo == "borde":
        fondo, letra, encima = config.BLANCO, config.ROJO, config.ROJO_CLARO
        borde = config.ROJO
    else:
        fondo, letra, encima = config.NEGRO, config.BLANCO, "#000000"
        borde = config.NEGRO

    boton_nuevo = tk.Button(padre, text=texto, command=comando,
                            font=(config.FUENTE, 10, "bold"), bg=fondo, fg=letra,
                            activebackground=encima, activeforeground=letra,
                            bd=0, relief="flat", cursor="hand2", pady=10,
                            highlightthickness=2, highlightbackground=borde,
                            highlightcolor=borde)
    boton_nuevo.pack(fill="x", padx=margen, pady=pady)
    boton_nuevo.bind("<Enter>", lambda e: boton_nuevo.config(bg=encima))
    boton_nuevo.bind("<Leave>", lambda e: boton_nuevo.config(bg=fondo))
    return boton_nuevo


class AreaDesplazable(tk.Frame):
    """Zona con barra de scroll para formularios largos.
    Lo que se quiera mostrar se pone dentro de self.contenido.
    El contenido se centra y no pasa de ancho_maximo."""

    def __init__(self, padre, ancho_maximo=860):
        super().__init__(padre, bg=config.BLANCO)
        self.ancho_maximo = ancho_maximo
        self.canvas = tk.Canvas(self, bg=config.BLANCO, highlightthickness=0, bd=0)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.contenido = tk.Frame(self.canvas, bg=config.BLANCO)
        self.ventana_interna = self.canvas.create_window((0, 0), window=self.contenido, anchor="nw")
        self.contenido.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._acomodar)

        # La rueda del mouse solo funciona mientras el mouse está encima
        self.canvas.bind("<Enter>", self._activar_rueda)
        self.canvas.bind("<Leave>", self._desactivar_rueda)

    def _acomodar(self, evento):
        ancho = min(evento.width, self.ancho_maximo)
        x = (evento.width - ancho) // 2
        self.canvas.itemconfig(self.ventana_interna, width=ancho)
        self.canvas.coords(self.ventana_interna, x, 0)

    def _activar_rueda(self, evento):
        self.canvas.bind_all("<MouseWheel>", self._rueda)       # Windows y Mac
        self.canvas.bind_all("<Button-4>", self._rueda)         # Linux (arriba)
        self.canvas.bind_all("<Button-5>", self._rueda)         # Linux (abajo)

    def _desactivar_rueda(self, evento):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _rueda(self, evento):
        if evento.num == 4 or evento.delta > 0:
            self.canvas.yview_scroll(-2, "units")
        else:
            self.canvas.yview_scroll(2, "units")

    def ir_a(self, widget):
        """Baja o sube hasta que se vea el widget indicado."""
        self.update_idletasks()
        alto_total = self.contenido.winfo_height()
        if alto_total <= 0:
            return
        y = widget.winfo_rooty() - self.contenido.winfo_rooty()
        self.canvas.yview_moveto(max(0, (y - 90) / alto_total))

    def destroy(self):
        self._desactivar_rueda(None)
        super().destroy()
