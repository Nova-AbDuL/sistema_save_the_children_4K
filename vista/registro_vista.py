# Vista del registro de voluntarios, el formulario
# Muestra el error de cada campo debajo en rojo
# No valida nada por su cuenta, le pregunta al controlador

import re
import tkinter as tk
from tkinter import messagebox

import config
from utilidades.widgets import AreaDesplazable, CampoArchivo, CampoLinea, CampoLista, boton, mostrar_respuesta


class RegistroVista(tk.Frame):
    def __init__(self, ventana, controlador, al_volver, al_terminar):
        """controlador es el RegistroControlador
        al_volver se llama al presionar Volver
        al_terminar se llama cuando el registro se guardó bien"""
        super().__init__(ventana, bg=config.BLANCO)
        self.controlador = controlador
        self.al_volver = al_volver
        self.al_terminar = al_terminar
        self.campos = {}  # nombre del campo a CampoLinea o CampoLista
        self.documentos = {}  # tipo de documento a CampoArchivo
        self.guardando = False  # evita guardar dos veces si hacen doble clic
        self.dibujar()

    # dibujo

    def dibujar(self):
        # Barra roja de arriba
        barra = tk.Frame(self, bg=config.ROJO, height=76)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        volver = tk.Label(barra, text="← Volver", font=(config.FUENTE, 10, "bold"),
                          fg=config.BLANCO, bg=config.ROJO, cursor="hand2")
        volver.pack(side="left", padx=(28, 24))
        volver.bind("<Button-1>", lambda e: self.al_volver())
        textos = tk.Frame(barra, bg=config.ROJO)
        textos.pack(side="left", pady=12)
        tk.Label(textos, text="Registro de voluntario", font=(config.FUENTE, 18, "bold"),
                 fg=config.BLANCO, bg=config.ROJO).pack(anchor="w")
        tk.Label(textos, text="Todos los campos son obligatorios, excepto el currículum", font=(config.FUENTE, 9),
                 fg=config.ROJO_CLARO, bg=config.ROJO).pack(anchor="w")

        # Zona con scroll
        self.area = AreaDesplazable(self)
        self.area.pack(fill="both", expand=True)
        contenido = self.area.contenido

        columnas = tk.Frame(contenido, bg=config.BLANCO)
        columnas.pack(fill="x", padx=30, pady=(8, 0))
        columnas.columnconfigure((0, 1), weight=1, uniform="columnas")
        izquierda = tk.Frame(columnas, bg=config.BLANCO)
        izquierda.grid(row=0, column=0, sticky="new", padx=(0, 22))
        derecha = tk.Frame(columnas, bg=config.BLANCO)
        derecha.grid(row=0, column=1, sticky="new", padx=(22, 0))

        # Columna izquierda, cuenta y datos personales
        self._seccion(izquierda, "DATOS DE LA CUENTA")
        self._campo(izquierda, "usuario", "USUARIO")
        self._campo(izquierda, "correo", "CORREO ELECTRÓNICO")
        self._campo(izquierda, "clave", "CONTRASEÑA", oculto=True)
        self._campo(izquierda, "clave2", "REPETIR CONTRASEÑA", oculto=True)
        self._seccion(izquierda, "DATOS PERSONALES")
        self._campo(izquierda, "nombres", "NOMBRES")
        a, b = self._par(izquierda)
        self._campo(a, "apellido_paterno", "APELLIDO PATERNO")
        self._campo(b, "apellido_materno", "APELLIDO MATERNO")

        # Columna derecha, documento, contacto y emergencia
        self._seccion(derecha, "DOCUMENTO Y CONTACTO")
        a, b = self._par(derecha, pesos=(2, 1))
        self._campo(a, "cedula", "CÉDULA DE IDENTIDAD")
        self._lista(b, "extension", "EXTENSIÓN", self.controlador.EXTENSIONES)
        a, b = self._par(derecha)
        self._campo(a, "fecha_nacimiento", "FECHA DE NACIMIENTO (DD/MM/AAAA)")
        self._lista(b, "genero", "GÉNERO", list(self.controlador.GENEROS))
        self._campo(derecha, "telefono", "TELÉFONO")
        self._campo(derecha, "direccion", "DIRECCIÓN (EN LA PAZ)")
        self._campo(derecha, "ocupacion", "OCUPACIÓN")
        self._seccion(derecha, "CONTACTO DE EMERGENCIA")
        self._campo(derecha, "contacto_emergencia", "NOMBRE COMPLETO DEL CONTACTO")
        self._campo(derecha, "telefono_emergencia", "TELÉFONO DEL CONTACTO")
        self._seccion(derecha, "DOCUMENTOS")
        tk.Label(derecha, text="PDF, JPG o PNG de hasta 3 MB cada uno. Solo los verá el administrador.",
                 font=(config.FUENTE, 8), fg=config.GRIS, bg=config.BLANCO, anchor="w").pack(fill="x", pady=(6, 0))
        for tipo, texto, _ in self.controlador.DOCUMENTOS:
            self._documento(derecha, tipo, texto.upper())

        # El formato de la fecha se arregla solo
        self.campos["fecha_nacimiento"].enlazar("<KeyRelease>", self._formatear_fecha)

        # Si cambian la contraseña o el teléfono se vuelve a revisar el campo que depende de ellos
        self.campos["clave"].enlazar("<KeyRelease>", lambda e: self._revisar("clave2", escribiendo=True))
        self.campos["telefono"].enlazar("<KeyRelease>", lambda e: self._revisar("telefono_emergencia", escribiendo=True))

        # Botones de abajo
        pie = tk.Frame(contenido, bg=config.BLANCO, width=380, height=120)
        pie.pack(pady=(26, 34))
        pie.pack_propagate(False)
        self.boton_crear = boton(pie, "CREAR MI CUENTA", self.registrar, "rojo", pady=(0, 0), margen=0)
        boton(pie, "CANCELAR", self.al_volver, "borde", pady=(10, 0), margen=0)

    def _seccion(self, padre, texto):
        tk.Label(padre, text=texto, font=(config.FUENTE, 10, "bold"), fg=config.ROJO,
                 bg=config.BLANCO, anchor="w").pack(fill="x", pady=(22, 0))
        tk.Frame(padre, height=1, bg=config.GRIS_CLARO).pack(fill="x", pady=(4, 0))

    def _par(self, padre, pesos=(1, 1)):
        """Crea dos columnas dentro de padre, devuelve (izquierda, derecha)"""
        fila = tk.Frame(padre, bg=config.BLANCO)
        fila.pack(fill="x")
        fila.columnconfigure(0, weight=pesos[0], uniform="par")
        fila.columnconfigure(1, weight=pesos[1], uniform="par")
        izq = tk.Frame(fila, bg=config.BLANCO)
        izq.grid(row=0, column=0, sticky="new", padx=(0, 8))
        der = tk.Frame(fila, bg=config.BLANCO)
        der.grid(row=0, column=1, sticky="new", padx=(8, 0))
        return izq, der

    def _campo(self, padre, nombre, titulo, oculto=False):
        campo = CampoLinea(padre, titulo, oculto=oculto, margen=0)
        campo.enlazar("<KeyRelease>", lambda e, n=nombre: self._revisar(n, escribiendo=True))
        campo.enlazar("<FocusOut>", lambda e, n=nombre: self._revisar(n))
        self.campos[nombre] = campo
        return campo

    def _documento(self, padre, tipo, titulo):
        campo = CampoArchivo(padre, titulo, lambda ruta, t=tipo: self._revisar_documento(t, ruta), margen=0)
        self.documentos[tipo] = campo

    def _revisar_documento(self, tipo, ruta):
        mensaje = self.controlador.validar_documento(tipo, ruta)
        if mensaje:
            self.documentos[tipo].error(mensaje)
        else:
            self.documentos[tipo].sin_error()

    def _lista(self, padre, nombre, titulo, opciones):
        campo = CampoLista(padre, titulo, opciones, margen=0)
        campo.enlazar("<<ComboboxSelected>>", lambda e, n=nombre: self._revisar(n))
        self.campos[nombre] = campo
        return campo

    # validar mientras escriben

    def _valores(self):
        return {nombre: campo.get() for nombre, campo in self.campos.items()}

    def _revisar(self, nombre, escribiendo=False):
        """Revisa un campo con el controlador y muestra u oculta su error
        Mientras escriben solo avisa los errores definitivos
        Lo incompleto se avisa al salir del campo o al guardar
        Si está vacío no molesta, los vacíos se avisan al crear la cuenta"""
        campo = self.campos[nombre]
        if campo.get().strip() == "":
            campo.sin_error()
            return
        mensaje = self.controlador.validar_campo(nombre, self._valores(), escribiendo)
        if mensaje:
            campo.error(mensaje)
        else:
            campo.sin_error()

    def _formatear_fecha(self, evento):
        """Mientras escriben solo números pone las barras de la fecha
        Si escriben algo raro no se toca y el controlador avisa el error"""
        if evento.keysym in ("BackSpace", "Delete"):
            return
        entrada = self.campos["fecha_nacimiento"].entrada
        texto = entrada.get()
        if not re.fullmatch(r"[0-9/]*", texto):
            return
        digitos = texto.replace("/", "")[:8]
        nuevo = digitos[:2]
        if len(digitos) > 2:
            nuevo += "/" + digitos[2:4]
        if len(digitos) > 4:
            nuevo += "/" + digitos[4:8]
        if nuevo != texto:
            entrada.delete(0, "end")
            entrada.insert(0, nuevo)
            self._revisar("fecha_nacimiento", escribiendo=True)

    # guardar

    def registrar(self):
        if self.guardando:
            return
        self.guardando = True
        try:
            rutas = {tipo: campo.get() for tipo, campo in self.documentos.items()}
            respuesta = self.controlador.registrar(self._valores(), rutas)
        finally:
            self.guardando = False

        # Primero se limpian los errores viejos y se marcan los nuevos
        for campo in list(self.campos.values()) + list(self.documentos.values()):
            campo.sin_error()
        for nombre, mensaje in respuesta.errores.items():
            if nombre.startswith("doc_"):
                self.documentos[nombre[4:]].error(mensaje)
            else:
                self.campos[nombre].error(mensaje)

        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            primero = next((n for n in self.controlador.CAMPOS if n in respuesta.errores), None)
            if primero:
                self.area.ir_a(self.campos[primero])
                self.campos[primero].enfocar()
            else:
                tipo = next((t for t, _, _ in self.controlador.DOCUMENTOS if "doc_" + t in respuesta.errores), None)
                if tipo:
                    self.area.ir_a(self.documentos[tipo])
            return

        messagebox.showinfo(respuesta.titulo, respuesta.mensaje, parent=self)
        self.al_terminar()
