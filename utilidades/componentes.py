# Piezas visuales que usan varias pantallas del panel: tarjetas, etiquetas de estado,
# botones pequeños y la página con scroll que lleva la ilustración abajo.

import tkinter as tk
from tkinter import ttk

import config
from utilidades import imagenes, tema


class Tarjeta(tk.Frame):
    """Recuadro blanco con un borde fino gris."""

    def __init__(self, padre, relleno=16, **opciones):
        super().__init__(padre, bg=config.BLANCO, highlightthickness=1,
                         highlightbackground=config.GRIS_CLARO, **opciones)
        self.interior = tk.Frame(self, bg=config.BLANCO)
        self.interior.pack(fill="both", expand=True, padx=relleno, pady=relleno)


def pildora(padre, estado, fondo_padre=config.BLANCO):
    """Etiqueta de color con el nombre del estado (Pendiente, Aceptada...)."""
    color_fondo, color_letra, texto = tema.ESTADOS.get(estado, (tema.GRIS_FONDO, config.GRIS, estado))
    return tk.Label(padre, text=texto, bg=color_fondo, fg=color_letra,
                    font=tema.f(9, "bold"), padx=10, pady=2)


def boton_pequeno(padre, texto, comando, estilo="rojo"):
    """Botón de tamaño normal (no ancho). Estilos: "rojo", "borde" y "gris" (desactivado)."""
    if estilo == "rojo":
        fondo, letra, encima = config.ROJO, config.BLANCO, config.ROJO_OSCURO
    elif estilo == "borde":
        fondo, letra, encima = config.BLANCO, config.ROJO, config.ROJO_CLARO
    else:
        fondo, letra, encima = tema.GRIS_FONDO, config.GRIS, tema.GRIS_FONDO
    nuevo = tk.Button(padre, text=texto, command=comando, font=tema.f(10, "bold"),
                      bg=fondo, fg=letra, activebackground=encima, activeforeground=letra,
                      bd=0, relief="flat", padx=16, pady=7, highlightthickness=1,
                      highlightbackground=config.ROJO if estilo != "gris" else config.GRIS_CLARO,
                      cursor="hand2" if estilo != "gris" else "arrow")
    if estilo == "gris":
        nuevo.config(state="disabled", disabledforeground=config.GRIS)
    else:
        nuevo.bind("<Enter>", lambda e: nuevo.config(bg=encima))
        nuevo.bind("<Leave>", lambda e: nuevo.config(bg=fondo))
    return nuevo


def enlace(padre, texto, comando, fondo=config.FONDO):
    """Texto rojo subrayado al que se le puede hacer clic."""
    etiqueta = tk.Label(padre, text=texto, font=tema.f(9, "underline"), fg=config.ROJO,
                        bg=fondo, cursor="hand2")
    etiqueta.bind("<Button-1>", lambda e: comando())
    return etiqueta


def titulo_seccion(padre, texto, fondo=config.FONDO):
    return tk.Label(padre, text=texto, font=tema.f(14, "bold"), fg=config.NEGRO, bg=fondo)


def _conectar_rueda(canvas, contenedor):
    """Hace que la rueda del mouse mueva el canvas, pero solo cuando el mouse está
    sobre el contenedor (así no se corta al pasar sobre las tarjetas)."""
    def mover(evento):
        if not str(evento.widget).startswith(str(contenedor)):
            return
        if canvas.yview() == (0.0, 1.0):
            return  # todo el contenido ya se ve, no hay nada que mover
        if evento.num == 4 or evento.delta > 0:
            canvas.yview_scroll(-2, "units")
        else:
            canvas.yview_scroll(2, "units")

    for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):   # Windows/Mac y Linux
        canvas.bind_all(evento, mover)


def _desconectar_rueda(canvas):
    for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        canvas.unbind_all(evento)


class ZonaDesplazable(tk.Frame):
    """Zona con barra de scroll: lo que no cabe se puede deslizar hacia abajo.
    Lo que se quiera mostrar se pone dentro de self.interior."""

    def __init__(self, padre, fondo=config.BLANCO):
        super().__init__(padre, bg=fondo)
        self.canvas = tk.Canvas(self, bg=fondo, highlightthickness=0, bd=0)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.interior = tk.Frame(self.canvas, bg=fondo)
        self._ventana = self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.interior.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self._ventana, width=e.width))
        _conectar_rueda(self.canvas, self)

    def destroy(self):
        _desconectar_rueda(self.canvas)
        super().destroy()


class Pagina(tk.Frame):
    """Página con scroll vertical. Lo que cambia se pone en self.cuerpo; abajo siempre
    queda la ilustración de los niños (con la frase "Juntos por la niñez" ya dibujada)."""

    ANCHO_MAX = 1100
    ANCHO_ILUSTRACION = 1000

    def __init__(self, padre):
        super().__init__(padre, bg=config.FONDO)
        self.canvas = tk.Canvas(self, bg=config.FONDO, highlightthickness=0, bd=0)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.contenido = tk.Frame(self.canvas, bg=config.FONDO)
        self.ventana_interna = self.canvas.create_window((0, 0), window=self.contenido, anchor="nw")
        self.contenido.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._acomodar)

        self.cuerpo = tk.Frame(self.contenido, bg=config.FONDO)
        self.cuerpo.pack(fill="x", padx=24)
        self._armar_pie()
        _conectar_rueda(self.canvas, self)

    def _armar_pie(self):
        imagen = imagenes.ilustracion(self.ANCHO_ILUSTRACION)
        if imagen is not None:
            tk.Label(self.contenido, image=imagen, bg=config.FONDO, bd=0).pack(anchor="w", padx=24, pady=(10, 0))

    def limpiar(self):
        """Borra el cuerpo para volver a dibujarlo (por ejemplo, después de postularse)."""
        for widget in self.cuerpo.winfo_children():
            widget.destroy()

    def _acomodar(self, evento):
        ancho = min(evento.width, self.ANCHO_MAX + 48)
        self.canvas.itemconfig(self.ventana_interna, width=ancho)
        self.canvas.coords(self.ventana_interna, (evento.width - ancho) // 2, 0)

    def destroy(self):
        _desconectar_rueda(self.canvas)
        super().destroy()


def tarjeta_estadistica(padre, nombre_icono, titulo, numero, pie="", al_pie=None):
    """Tarjeta con ícono, título gris, número grande y, si se pide, una línea roja
    debajo (por ejemplo "Ver detalle →"; si al_pie existe, se puede hacer clic)."""
    tarjeta = Tarjeta(padre, relleno=14)
    fondo_icono = tk.Frame(tarjeta.interior, bg=config.ROJO_CLARO, width=56, height=56)
    fondo_icono.pack(side="left")
    fondo_icono.pack_propagate(False)
    tk.Label(fondo_icono, image=imagenes.icono(nombre_icono, "rojo", 30), bg=config.ROJO_CLARO).pack(expand=True)
    columna = tk.Frame(tarjeta.interior, bg=config.BLANCO)
    columna.pack(side="left", padx=(14, 0))
    tk.Label(columna, text=titulo, font=tema.f(10), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w")
    tk.Label(columna, text=str(numero), font=tema.f(18, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
    if pie:
        if al_pie:
            enlace(columna, pie, al_pie, config.BLANCO).pack(anchor="w")
        else:
            tk.Label(columna, text=pie, font=tema.f(9), fg=config.ROJO, bg=config.BLANCO).pack(anchor="w")
    return tarjeta


def linea_con_icono(padre, nombre_icono, texto, fondo=config.BLANCO, color=config.GRIS):
    """Una fila pequeña: ícono rojo + texto."""
    fila = tk.Frame(padre, bg=fondo)
    tk.Label(fila, image=imagenes.icono(nombre_icono, "rojo", 16), bg=fondo).pack(side="left")
    tk.Label(fila, text=texto, font=tema.f(9), fg=color, bg=fondo).pack(side="left", padx=(6, 0))
    return fila


class MenuUsuario(tk.Frame):
    """Panel pequeño que se abre debajo del nombre: cabecera con la inicial, nombre y
    "Ver perfil", una lista de opciones y, al final, "Cerrar sesión".
    Es un Frame dentro de la ventana (no una ventana aparte): así su posición no depende
    de las coordenadas de pantalla, que fallan con algunos gestores de ventanas de Linux."""

    def __init__(self, ancla, nombre, rol, opciones, al_ver_perfil, al_cerrar_sesion, cerrar):
        self.raiz = ancla.winfo_toplevel()
        super().__init__(self.raiz, bg=config.ROJO)   # el fondo rojo se ve como un borde de 2 px
        marco = tk.Frame(self, bg=config.BLANCO)
        marco.pack(padx=2, pady=2)

        def ejecutar(funcion):
            cerrar()
            funcion()

        # Cabecera: círculo con la inicial + nombre + "Ver perfil"
        cabecera = tk.Frame(marco, bg=config.BLANCO)
        cabecera.pack(fill="x", padx=16, pady=(14, 10))
        avatar = tk.Canvas(cabecera, width=44, height=44, bg=config.BLANCO, highlightthickness=0)
        avatar.create_oval(1, 1, 43, 43, fill=config.ROJO, outline=config.ROJO)
        avatar.create_text(22, 22, text=nombre[:1].upper(), fill=config.BLANCO, font=tema.f(15, "bold"))
        avatar.pack(side="left")
        datos = tk.Frame(cabecera, bg=config.BLANCO)
        datos.pack(side="left", padx=(12, 0))
        tk.Label(datos, text=nombre, font=tema.f(11, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
        tk.Label(datos, text=rol, font=tema.f(8), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w")
        enlace(datos, "Ver perfil", lambda: ejecutar(al_ver_perfil), config.BLANCO).pack(anchor="w")

        # Opciones
        for texto, funcion in opciones:
            tk.Frame(marco, height=1, bg=config.GRIS_CLARO).pack(fill="x")
            self._opcion(marco, texto, lambda f=funcion: ejecutar(f), config.NEGRO)
        tk.Frame(marco, height=1, bg=config.GRIS_CLARO).pack(fill="x")
        self._opcion(marco, "Cerrar sesión", lambda: ejecutar(al_cerrar_sesion), config.ROJO)

        # Posición: justo debajo del nombre, alineado a la derecha, dentro de la ventana
        self.update_idletasks()
        ancho = max(self.winfo_reqwidth(), 260)
        ax, ay, pieza = 0, 0, ancla                  # posición del ancla respecto a la ventana
        while pieza is not self.raiz:
            ax += pieza.winfo_x()
            ay += pieza.winfo_y()
            pieza = pieza.master
        x = ax + ancla.winfo_width() - ancho
        x = max(0, min(x, self.raiz.winfo_width() - ancho))
        y = ay + ancla.winfo_height() + 4
        self.place(x=x, y=y, width=ancho)
        self.lift()

    def _opcion(self, padre, texto, comando, color):
        fila = tk.Label(padre, text=texto, font=tema.f(10), fg=color, bg=config.BLANCO, anchor="w",
                        padx=16, pady=9, cursor="hand2")
        fila.pack(fill="x")
        fila.bind("<Enter>", lambda e: fila.config(bg=config.ROJO_CLARO))
        fila.bind("<Leave>", lambda e: fila.config(bg=config.BLANCO))
        fila.bind("<Button-1>", lambda e: comando())


class BarraSuperior(tk.Frame):
    """Barra roja de arriba, la MISMA para el voluntario y el administrador:
    logo, pestañas y, a la derecha, el usuario con su panel de opciones.
    pestanas: lista de (clave, texto). al_elegir(clave) se llama al hacer clic en una pestaña.
    opciones: lista de (texto, función) para el panel del usuario."""

    def __init__(self, padre, pestanas, al_elegir, rol, nombre, opciones, al_ver_perfil, al_cerrar_sesion):
        super().__init__(padre, bg=config.ROJO)
        self.pestanas = {}
        self.menu = None
        self.nombre, self.rol = nombre, rol
        self.opciones, self.al_ver_perfil, self.al_cerrar_sesion = opciones, al_ver_perfil, al_cerrar_sesion

        # Logo
        logo = tk.Frame(self, bg=config.ROJO)
        logo.pack(side="left", padx=(20, 18))
        imagen_logo = imagenes.logo(40, blanco=True)
        if imagen_logo is not None:
            tk.Label(logo, image=imagen_logo, bg=config.ROJO).pack(pady=10)
        else:
            tk.Label(logo, image=imagenes.icono("corazon", "blanco", 26), bg=config.ROJO).pack(side="left", pady=14)
            tk.Label(logo, text="Voluntariado", font=tema.f(12, "bold"), fg=config.BLANCO,
                     bg=config.ROJO).pack(side="left", padx=(8, 0))

        # Usuario (a la derecha): círculo con la inicial + saludo. Al hacer clic abre el panel.
        self.usuario = tk.Frame(self, bg=config.ROJO, cursor="hand2")
        self.usuario.pack(side="right", padx=20)
        avatar = tk.Canvas(self.usuario, width=38, height=38, bg=config.ROJO, highlightthickness=0)
        avatar.create_oval(1, 1, 37, 37, fill=config.BLANCO, outline=config.BLANCO)
        avatar.create_text(19, 19, text=nombre[:1].upper(), fill=config.ROJO, font=tema.f(13, "bold"))
        avatar.pack(side="left")
        textos = tk.Frame(self.usuario, bg=config.ROJO)
        textos.pack(side="left", padx=(8, 0))
        tk.Label(textos, text="Hola, " + nombre.split(" ")[0], font=tema.f(10, "bold"), fg=config.BLANCO,
                 bg=config.ROJO, cursor="hand2").pack(anchor="w")
        tk.Label(textos, text=rol + "  ▾", font=tema.f(8), fg=config.ROJO_CLARO, bg=config.ROJO,
                 cursor="hand2").pack(anchor="w")
        self.piezas_usuario = [self.usuario, avatar, textos] + list(textos.winfo_children())
        for pieza in self.piezas_usuario:
            pieza.bind("<Button-1>", self._alternar_menu)

        # Pestañas
        for clave, texto in pestanas:
            cuadro = tk.Frame(self, bg=config.ROJO, cursor="hand2")
            cuadro.pack(side="left")
            etiqueta = tk.Label(cuadro, text=texto, font=tema.f(10, "bold"), fg=config.ROJO_CLARO,
                                bg=config.ROJO, cursor="hand2", padx=12, pady=20)
            etiqueta.pack()
            raya = tk.Frame(cuadro, height=3, bg=config.ROJO)
            raya.pack(fill="x")
            for pieza in (cuadro, etiqueta):
                pieza.bind("<Button-1>", lambda e, c=clave: al_elegir(c))
            self.pestanas[clave] = (etiqueta, raya)

    # ---------- Panel del usuario ----------
    def _alternar_menu(self, evento=None):
        if self.menu is not None:
            self._cerrar_menu()
            return
        self.menu = MenuUsuario(self.usuario, self.nombre, self.rol, self.opciones,
                                self.al_ver_perfil, self.al_cerrar_sesion, self._cerrar_menu)
        raiz = self.winfo_toplevel()
        self._id_clic = raiz.bind("<Button-1>", self._clic_fuera, add="+")
        self._id_esc = raiz.bind("<Escape>", lambda e: self._cerrar_menu(), add="+")

    def _clic_fuera(self, evento):
        """Cualquier clic fuera del panel lo cierra."""
        if self.menu is None:
            return
        if str(evento.widget) in [str(p) for p in self.piezas_usuario]:
            return   # el clic en el nombre lo maneja _alternar_menu
        if str(evento.widget).startswith(str(self.menu)):
            return
        self._cerrar_menu()

    def _cerrar_menu(self):
        if self.menu is None:
            return
        raiz = self.winfo_toplevel()
        raiz.unbind("<Button-1>", self._id_clic)
        raiz.unbind("<Escape>", self._id_esc)
        self.menu.destroy()
        self.menu = None

    def marcar(self, clave):
        """Resalta la pestaña activa (si clave no es una pestaña, ninguna queda marcada)."""
        for c, (etiqueta, raya) in self.pestanas.items():
            activa = c == clave
            etiqueta.config(fg=config.BLANCO if activa else config.ROJO_CLARO)
            raya.config(bg=config.BLANCO if activa else config.ROJO)


def bloque_documentos(padre, lista, al_abrir, al_verificar):
    """Lista de documentos de una persona, una fila cada uno: nombre, estado y los botones
    Abrir / Verificar. lista: [{id_usuario, tipo, texto, estado}] que arma el controlador."""
    tk.Label(padre, text="Documentos", font=tema.f(9, "bold"), fg=config.ROJO,
             bg=config.BLANCO).pack(anchor="w", pady=(8, 2))
    if not lista:
        tk.Label(padre, text="No tiene documentos guardados.", font=tema.f(9), fg=config.GRIS,
                 bg=config.BLANCO).pack(anchor="w")
    for doc in lista:
        fila = tk.Frame(padre, bg=config.BLANCO)
        fila.pack(fill="x", pady=2)
        tk.Label(fila, text=doc["texto"].replace(" (opcional)", ""), font=tema.f(9), fg=config.NEGRO,
                 bg=config.BLANCO, anchor="w", wraplength=150, justify="left").pack(side="left")
        botones = tk.Frame(fila, bg=config.BLANCO)
        botones.pack(side="right")
        if doc["estado"] == "verificado":
            tk.Label(botones, text="✔", font=tema.f(9, "bold"), fg=config.GRIS,
                     bg=config.BLANCO).pack(side="right", padx=(6, 0))
        else:
            boton_pequeno(botones, "Verificar", lambda d=doc: al_verificar(d["id_usuario"], d["tipo"]),
                          "rojo").pack(side="right", padx=(6, 0))
        boton_pequeno(botones, "Abrir", lambda d=doc: al_abrir(d["id_usuario"], d["tipo"]),
                      "borde").pack(side="right")
