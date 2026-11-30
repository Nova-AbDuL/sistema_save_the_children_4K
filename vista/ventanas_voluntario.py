# Ventanas emergentes del panel del voluntario
# VentanaMotivo pide el motivo al postularse
# VentanaEstados explica qué significa cada estado

import tkinter as tk

import config
from utilidades import imagenes, tema
from utilidades.componentes import boton_pequeno, linea_con_icono, pildora
from utilidades.widgets import mostrar_respuesta


class VentanaBase(tk.Toplevel):
    """Base, ventana modal centrada sobre la principal"""

    def __init__(self, padre, titulo, ancho, alto):
        super().__init__(padre, bg=config.BLANCO)
        self.title(titulo)
        self.resizable(False, False)
        principal = padre.winfo_toplevel()
        self.transient(principal)
        x = principal.winfo_rootx() + (principal.winfo_width() - ancho) // 2
        y = principal.winfo_rooty() + (principal.winfo_height() - alto) // 3
        self.geometry(f"{ancho}x{alto}+{max(x, 0)}+{max(y, 0)}")
        self.wait_visibility()  # en Linux hay que esperar a que se vea antes de grab_set
        self.grab_set()


class VentanaMotivo(VentanaBase):
    def __init__(self, padre, nombre_actividad, enviar, al_terminar, titulo="Postularme",
                 encabezado="Postularme a la actividad", pregunta="¿Por qué quieres participar?",
                 boton="Enviar postulación", nota="Entre 5 y 255 caracteres."):
        """enviar(motivo) debe devolver una Respuesta
        al_terminar() se llama si salió bien
        Los textos se pueden cambiar para reutilizar la ventana"""
        super().__init__(padre, titulo, 520, 360)
        self.enviar = enviar
        self.al_terminar = al_terminar

        tk.Label(self, text=encabezado, font=tema.f(10), fg=config.GRIS,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(22, 0))
        tk.Label(self, text=nombre_actividad, font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO, wraplength=460, justify="left").pack(anchor="w", padx=28)
        tk.Label(self, text=pregunta, font=tema.f(10, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(16, 4))

        self.texto = tk.Text(self, height=5, wrap="word", font=tema.f(10), bd=0, relief="flat",
                             highlightthickness=1, highlightbackground=config.GRIS_CLARO,
                             highlightcolor=config.ROJO, padx=8, pady=8)
        self.texto.pack(fill="x", padx=28)
        self.texto.focus_set()
        tk.Label(self, text=nota, font=tema.f(8), fg=config.GRIS,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(4, 0))

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(fill="x", padx=28, pady=20)
        boton_pequeno(botones, boton, self._enviar).pack(side="right")
        boton_pequeno(botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))

    def _enviar(self):
        respuesta = self.enviar(self.texto.get("1.0", "end"))
        mostrar_respuesta(respuesta, self)
        if respuesta.ok:
            self.destroy()
            self.al_terminar()


class VentanaEstados(VentanaBase):
    def __init__(self, padre, textos):
        """textos viene del controlador"""
        super().__init__(padre, "¿Qué significan los estados?", 580, 650)
        tk.Label(self, text="¿Qué significan los estados?", font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(22, 4))

        for grupo, filas in textos.items():
            tk.Label(self, text=grupo, font=tema.f(10, "bold"), fg=config.ROJO,
                     bg=config.BLANCO).pack(anchor="w", padx=28, pady=(14, 4))
            for estado, explicacion in filas:
                fila = tk.Frame(self, bg=config.BLANCO)
                fila.pack(fill="x", padx=28, pady=3)
                marco = tk.Frame(fila, bg=config.BLANCO, width=100)
                marco.pack(side="left", anchor="n")
                marco.pack_propagate(False)
                pildora(marco, estado).pack(anchor="w")
                tk.Label(fila, text=explicacion, font=tema.f(9), fg=config.NEGRO, bg=config.BLANCO,
                         wraplength=420, justify="left").pack(side="left", anchor="n")

        boton_pequeno(self, "Entendido", self.destroy).pack(side="bottom", anchor="e", padx=28, pady=20)


class VentanaDetalleActividad(VentanaBase):
    """Muestra todos los datos de una actividad, desde aquí se puede postular"""

    def __init__(self, padre, a, al_postular):
        """a es el diccionario de la actividad
        al_postular(a) se llama si presiona Postularme"""
        super().__init__(padre, a["nombre"], 560, 640)
        self.a = a
        self.al_postular = al_postular

        tk.Label(self, image=imagenes.foto_actividad(a["imagen"], 504, 220, a["color"]),
                 bg=config.BLANCO).pack(padx=28, pady=(24, 0))

        etiquetas = tk.Frame(self, bg=config.BLANCO)
        etiquetas.pack(anchor="w", padx=28, pady=(14, 0))
        tk.Label(etiquetas, text=a["categoria"], font=tema.f(8, "bold"), fg=config.BLANCO, bg=a["color"],
                 padx=8, pady=1).pack(side="left")
        if a["estado"] == "en_curso":
            pildora(etiquetas, "en_curso").pack(side="left", padx=6)

        tk.Label(self, text=a["nombre"], font=tema.f(15, "bold"), fg=config.NEGRO, bg=config.BLANCO,
                 wraplength=500, justify="left").pack(anchor="w", padx=28, pady=(6, 4))
        tk.Label(self, text=a["descripcion"] or "Sin descripción.", font=tema.f(10), fg=config.GRIS,
                 bg=config.BLANCO, wraplength=500, justify="left").pack(anchor="w", padx=28, pady=(0, 8))

        linea_con_icono(self, "calendario", a["fecha_texto"]).pack(anchor="w", padx=28, pady=1)
        linea_con_icono(self, "reloj", a["horario"]).pack(anchor="w", padx=28, pady=1)
        linea_con_icono(self, "inicio", a["lugar"]).pack(anchor="w", padx=28, pady=1)
        linea_con_icono(self, "voluntarios", a["cupos_texto"]).pack(anchor="w", padx=28, pady=1)

        botones = tk.Frame(self, bg=config.BLANCO)
        botones.pack(side="bottom", fill="x", padx=28, pady=20)
        boton_pequeno(botones, "Cerrar", self.destroy, "borde").pack(side="right")
        if a["accion"] == "postular":
            boton_pequeno(botones, "Postularme", self._postular).pack(side="right", padx=(0, 10))
        elif a["accion"] == "ya_postulo":
            pildora(botones, a["mi_estado"]).pack(side="right", padx=(0, 10))
            tk.Label(botones, text="Tu postulación:", font=tema.f(9), fg=config.GRIS,
                     bg=config.BLANCO).pack(side="right")
        else:
            boton_pequeno(botones, a["texto_boton"], None, "gris").pack(side="right", padx=(0, 10))

    def _postular(self):
        self.destroy()
        self.al_postular(self.a)
