# Ventanitas del módulo Actividades del administrador:
#   VentanaActividad -> formulario para crear o editar una actividad
#   VentanaLugar     -> formulario para agregar un lugar nuevo
# Solo dibujan: las validaciones y las reglas están en el controlador.

import os
import tkinter as tk
from tkinter import filedialog, messagebox

import config
from utilidades import tema
from utilidades.componentes import ZonaDesplazable, boton_pequeno, enlace
from utilidades.widgets import CampoFecha, CampoHora, CampoLinea, CampoLista, CampoTexto, mostrar_respuesta
from vista.ventanas_voluntario import VentanaBase


def _poner(campo, valor):
    """Escribe un valor en un campo (sirve para los de texto y para las listas)."""
    if isinstance(campo, CampoLista):
        campo.lista.set(valor)
    elif hasattr(campo, "poner"):        # texto de varias líneas, fecha
        campo.poner(valor)
    else:
        campo.entrada.delete(0, "end")
        campo.entrada.insert(0, valor)


class _FormularioBase(VentanaBase):
    """Parte común: título, zona con scroll para los campos y botones abajo."""

    def __init__(self, padre, controlador, titulo, ancho, alto):
        super().__init__(padre, titulo, ancho, alto)
        self.controlador = controlador
        self.campos = {}
        self.guardando = False

        tk.Label(self, text=titulo, font=tema.f(14, "bold"), fg=config.NEGRO,
                 bg=config.BLANCO).pack(anchor="w", padx=28, pady=(22, 0))
        self.botones = tk.Frame(self, bg=config.BLANCO)
        self.botones.pack(side="bottom", fill="x", padx=28, pady=16)
        self.zona = ZonaDesplazable(self)
        self.zona.pack(fill="both", expand=True, padx=(28, 12))
        self.cuerpo = tk.Frame(self.zona.interior, bg=config.BLANCO)
        self.cuerpo.pack(fill="x", padx=(0, 16))

    def _par(self, padre):
        fila = tk.Frame(padre, bg=config.BLANCO)
        fila.pack(fill="x")
        fila.columnconfigure(0, weight=1, uniform="par")
        fila.columnconfigure(1, weight=1, uniform="par")
        izq = tk.Frame(fila, bg=config.BLANCO)
        izq.grid(row=0, column=0, sticky="new", padx=(0, 8))
        der = tk.Frame(fila, bg=config.BLANCO)
        der.grid(row=0, column=1, sticky="new", padx=(8, 0))
        return izq, der

    def _campo(self, padre, nombre, titulo):
        campo = CampoLinea(padre, titulo, margen=0)
        campo.enlazar("<KeyRelease>", lambda e, n=nombre: self._revisar(n, escribiendo=True))
        campo.enlazar("<FocusOut>", lambda e, n=nombre: self._revisar(n))
        self.campos[nombre] = campo
        return campo

    def _texto(self, padre, nombre, titulo, alto=3):
        campo = CampoTexto(padre, titulo, alto=alto, margen=0)
        campo.enlazar("<KeyRelease>", lambda e, n=nombre: self._revisar(n, escribiendo=True))
        campo.enlazar("<FocusOut>", lambda e, n=nombre: self._revisar(n))
        self.campos[nombre] = campo
        return campo

    def _lista(self, padre, nombre, titulo, opciones):
        campo = CampoLista(padre, titulo, opciones, margen=0)
        campo.enlazar("<<ComboboxSelected>>", lambda e, n=nombre: self._revisar(n))
        self.campos[nombre] = campo
        return campo

    def _fecha(self, padre, nombre, titulo, minimo, maximo, al_elegir=None):
        """Fecha con calendario: no se escribe y no deja elegir días fuera del rango."""
        campo = CampoFecha(padre, titulo, minimo, maximo, margen=0)
        campo.enlazar("<<ComboboxSelected>>", lambda e, n=nombre: self._revisar(n))
        if al_elegir:
            campo.enlazar("<<ComboboxSelected>>", al_elegir)
        self.campos[nombre] = campo
        return campo

    def _hora(self, padre, nombre, titulo, al_elegir=None):
        """Lista de horas: el controlador dice cuáles se ofrecen."""
        campo = CampoHora(padre, titulo, [], margen=0)
        campo.enlazar("<<ComboboxSelected>>", lambda e, n=nombre: self._revisar(n))
        if al_elegir:
            campo.enlazar("<<ComboboxSelected>>", al_elegir)
        self.campos[nombre] = campo
        return campo

    def _valores(self):
        return {nombre: campo.get() for nombre, campo in self.campos.items()}

    def _revisar(self, nombre, escribiendo=False):
        """Muestra u oculta el error de un campo. Los vacíos se avisan al guardar."""
        campo = self.campos[nombre]
        if campo.get().strip() == "":
            campo.sin_error()
            return
        mensaje = self.controlador.validar_campo(nombre, self._valores(), escribiendo)
        if mensaje:
            campo.error(mensaje)
        else:
            campo.sin_error()

    def _mostrar_errores(self, respuesta, orden):
        for campo in self.campos.values():
            campo.sin_error()
        for nombre, mensaje in respuesta.errores.items():
            if nombre in self.campos:
                self.campos[nombre].error(mensaje)
        primero = next((n for n in orden if n in respuesta.errores and n in self.campos), None)
        if primero:
            self.campos[primero].enfocar()


class VentanaActividad(_FormularioBase):
    def __init__(self, padre, controlador, al_guardar, id_actividad=None, valores=None):
        """id_actividad=None crea una actividad nueva; con id, edita esa (valores = datos actuales).
        al_guardar(id) se llama cuando se guardó bien."""
        titulo = "Nueva actividad" if id_actividad is None else "Editar actividad"
        super().__init__(padre, controlador, titulo, 700, 680)
        self.id_actividad = id_actividad
        self.al_guardar = al_guardar
        self.ruta_foto = ""

        opciones = controlador.opciones_formulario()
        if not opciones.ok:
            mostrar_respuesta(opciones, self)
            self.after(10, self.destroy)
            return
        c = self.cuerpo
        self._campo(c, "nombre", "NOMBRE DE LA ACTIVIDAD")
        self._texto(c, "descripcion", "DESCRIPCIÓN (10 A 255 CARACTERES)")

        izq, der = self._par(c)
        self._lista(izq, "categoria", "CATEGORÍA", opciones.datos["categorias"])
        self._lista(der, "lugar", "LUGAR", opciones.datos["lugares"])
        enlace(der, "+ Agregar un lugar nuevo", self._nuevo_lugar, fondo=config.BLANCO).pack(anchor="w", pady=(4, 0))

        izq, der = self._par(c)
        minimo, maximo = controlador.rango_fecha()
        self._fecha(izq, "fecha", "FECHA", minimo, maximo, self._al_cambiar_fecha)
        self._campo(der, "cupo", "CUPO (VOLUNTARIOS)")

        izq, der = self._par(c)
        self._hora(izq, "hora_inicio", "HORA DE INICIO", self._al_cambiar_inicio)
        self._hora(der, "hora_fin", "HORA DE FIN")

        # Foto (opcional)
        tk.Label(c, text="FOTO (OPCIONAL, JPG O PNG)", font=tema.f(8, "bold"), fg=config.GRIS,
                 bg=config.BLANCO).pack(anchor="w", pady=(14, 4))
        fila = tk.Frame(c, bg=config.BLANCO)
        fila.pack(fill="x")
        boton_pequeno(fila, "Elegir imagen", self._elegir_foto, "borde").pack(side="left")
        self.texto_foto = tk.Label(fila, text="Sin foto", font=tema.f(9), fg=config.GRIS, bg=config.BLANCO,
                                   wraplength=380, justify="left")
        self.texto_foto.pack(side="left", padx=10)
        self.error_foto = tk.Label(c, text="", font=tema.f(8), fg=config.ROJO, bg=config.BLANCO, anchor="w")
        self.error_foto.pack(fill="x", pady=(3, 8))

        if valores:
            for nombre, campo in self.campos.items():
                _poner(campo, valores.get(nombre, ""))
            if valores.get("imagen"):
                self.texto_foto.config(text=f"Foto actual: {valores['imagen']} (elige otra para cambiarla)")
        self._actualizar_horas()

        boton_pequeno(self.botones, "Guardar" if id_actividad else "Crear actividad", self._guardar).pack(side="right")
        boton_pequeno(self.botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))
        self.campos["nombre"].enfocar()

    # ---------- Fecha y horas (las listas de horas las decide el controlador) ----------
    def _actualizar_horas(self):
        """Pide al controlador las horas permitidas para la fecha y el inicio elegidos."""
        v = self._valores()
        horas = self.controlador.horarios(v["fecha"], v["hora_inicio"])
        self.campos["hora_inicio"].opciones(horas["inicio"])
        horas = self.controlador.horarios(v["fecha"], self.campos["hora_inicio"].get())
        self.campos["hora_fin"].opciones(horas["fin"])

    def _al_cambiar_fecha(self, evento=None):
        self._actualizar_horas()
        for nombre in ("hora_inicio", "hora_fin"):
            self._revisar(nombre)

    def _al_cambiar_inicio(self, evento=None):
        self._actualizar_horas()
        self._revisar("hora_fin")

    def _elegir_foto(self):
        ruta = filedialog.askopenfilename(parent=self, title="Elegir foto de la actividad",
                                          filetypes=[("Imágenes", "*.jpg *.jpeg *.png")])
        if ruta:
            self.ruta_foto = ruta
            self.texto_foto.config(text=os.path.basename(ruta))
            self.error_foto.config(text="")

    def _nuevo_lugar(self):
        def al_crear(nombre):
            lugares = self.controlador.opciones_formulario().datos["lugares"]
            self.campos["lugar"].lista.config(values=lugares)
            self.campos["lugar"].lista.set(nombre)
            self.campos["lugar"].sin_error()
        VentanaLugar(self, self.controlador, al_crear)

    def _guardar(self):
        if self.guardando:
            return
        self.guardando = True
        try:
            respuesta = self.controlador.guardar(self._valores(), self.id_actividad, self.ruta_foto)
        finally:
            self.guardando = False
        self._mostrar_errores(respuesta, self.controlador.CAMPOS)
        self.error_foto.config(text=respuesta.errores.get("foto", ""))
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        messagebox.showinfo(respuesta.titulo, respuesta.mensaje, parent=self)
        self.destroy()
        self.al_guardar(respuesta.datos)


class VentanaLugar(_FormularioBase):
    def __init__(self, padre, controlador, al_crear):
        """al_crear(nombre) se llama cuando el lugar se guardó bien."""
        super().__init__(padre, controlador, "Nuevo lugar", 480, 560)
        self.al_crear = al_crear
        c = self.cuerpo
        self._campo(c, "lugar_nombre", "NOMBRE DEL LUGAR")
        self._campo(c, "lugar_direccion", "DIRECCIÓN")
        self._lista(c, "lugar_macrodistrito", "MACRODISTRITO (LA PAZ)", self.controlador.MACRODISTRITOS)
        self._campo(c, "lugar_referencia", "REFERENCIA (OPCIONAL)")
        boton_pequeno(self.botones, "Guardar lugar", self._guardar).pack(side="right")
        boton_pequeno(self.botones, "Cancelar", self.destroy, "borde").pack(side="right", padx=(0, 10))
        self.campos["lugar_nombre"].enfocar()

    def _guardar(self):
        respuesta = self.controlador.crear_lugar(self._valores())
        self._mostrar_errores(respuesta, self.controlador.CAMPOS_LUGAR)
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        messagebox.showinfo(respuesta.titulo, respuesta.mensaje, parent=self)
        self.destroy()
        self.al_crear(respuesta.datos)
