# Vista de inicio del voluntario (pestaña Actividades)
# Bienvenida, 3 tarjetas de resumen y dos columnas
# (próximas actividades y mis postulaciones con donar)
# Solo dibuja, no usa SQL ni valida nada, le pide todo al controlador

import tkinter as tk

import config
from utilidades import imagenes, tema
from utilidades.componentes import Pagina, Tarjeta, enlace, pildora, tarjeta_estadistica
from utilidades.widgets import mostrar_respuesta
from vista.ventanas_voluntario import VentanaDetalleActividad, VentanaEstados, VentanaMotivo


class ActividadesVista(Pagina):
    def __init__(self, padre, controlador, panel):
        super().__init__(padre)
        self.controlador = controlador
        self.panel = panel
        self.cargar()

    def cargar(self):
        respuesta = self.controlador.datos_inicio()
        if not respuesta.ok:
            mostrar_respuesta(respuesta, self)
            return
        self.limpiar()
        datos = respuesta.datos
        self._bienvenida(datos)
        if datos["estado_cuenta"] != "aprobado":
            self._aviso_cuenta(datos)
        self._estadisticas(datos)

        columnas = tk.Frame(self.cuerpo, bg=config.FONDO)
        columnas.pack(fill="x", pady=(14, 0))
        columnas.columnconfigure(0, weight=11, uniform="columna")
        columnas.columnconfigure(1, weight=9, uniform="columna")
        self._tarjeta_proximas(columnas, datos["actividades"]).grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        derecha = tk.Frame(columnas, bg=config.FONDO)
        derecha.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self._tarjeta_postulaciones(derecha, datos["postulaciones"]).pack(fill="x")
        self._tarjeta_donar(derecha).pack(fill="x", pady=(14, 0))

    # partes de la pantalla
    def _bienvenida(self, datos):
        fila = tk.Frame(self.cuerpo, bg=config.FONDO)
        fila.pack(fill="x", pady=(20, 6))
        tk.Label(fila, image=imagenes.icono("corazon_destellos", "rojo", 48), bg=config.FONDO).pack(side="left", padx=(0, 14))
        columna = tk.Frame(fila, bg=config.FONDO)
        columna.pack(side="left")
        tk.Label(columna, text="¡Hola, " + datos["nombre"] + "!", font=tema.f(20, "bold"),
                 fg=config.NEGRO, bg=config.FONDO).pack(anchor="w")
        tk.Label(columna, text="Gracias por ser parte de Manos Unidas.",
                 font=tema.f(10), fg=config.GRIS, bg=config.FONDO).pack(anchor="w")

    def _aviso_cuenta(self, datos):
        """Cuadro de aviso cuando la cuenta todavía no está aprobada"""
        if datos["estado_cuenta"] == "pendiente":
            fondo, borde, letra = tema.AMARILLO, tema.AMARILLO_BORDE, tema.AMARILLO_TEXTO
        else:
            fondo, borde, letra = config.ROJO_CLARO, config.ROJO, config.ROJO_OSCURO
        caja = tk.Frame(self.cuerpo, bg=fondo, highlightthickness=1, highlightbackground=borde)
        caja.pack(fill="x", pady=(8, 4))
        tk.Label(caja, text=datos["mensaje_cuenta"], font=tema.f(10), fg=letra, bg=fondo,
                 wraplength=900, justify="left").pack(anchor="w", padx=16, pady=(10, 2))
        enlace(caja, "¿Qué significan los estados?", self._abrir_estados, fondo).pack(anchor="w", padx=16, pady=(0, 10))

    def _estadisticas(self, datos):
        fila = tk.Frame(self.cuerpo, bg=config.FONDO)
        fila.pack(fill="x", pady=(12, 0))
        fila.columnconfigure((0, 1, 2), weight=1, uniform="estadistica")
        tarjetas = [
            tarjeta_estadistica(fila, "calendario", "Mis postulaciones", datos["total_postulaciones"],
                                "Ver detalle →", lambda: self.panel.ir_a("postulaciones")),
            tarjeta_estadistica(fila, "reloj", "Horas acumuladas", datos["total_horas"],
                                "Ver historial →", lambda: self.panel.ir_a("horas")),
            tarjeta_estadistica(fila, "estrella", "Actividades realizadas", datos["actividades_realizadas"],
                                "¡Sigue participando!"),
        ]
        for columna, tarjeta in enumerate(tarjetas):
            tarjeta.grid(row=0, column=columna, sticky="ew", padx=(0 if columna == 0 else 8, 0 if columna == 2 else 8))

    def _encabezado(self, tarjeta, icono, titulo, texto_enlace, al_enlace):
        """Fila de arriba de una tarjeta, ícono y título a la izquierda y enlace a la derecha"""
        fila = tk.Frame(tarjeta.interior, bg=config.BLANCO)
        fila.pack(fill="x")
        tk.Label(fila, image=imagenes.icono(icono, "rojo", 26), bg=config.BLANCO).pack(side="left")
        tk.Label(fila, text=titulo, font=tema.f(13, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(side="left", padx=10)
        enlace(fila, texto_enlace, al_enlace, config.BLANCO).pack(side="right")
        tk.Frame(tarjeta.interior, height=1, bg=config.GRIS_CLARO).pack(fill="x", pady=(10, 4))

    def _tarjeta_proximas(self, padre, actividades):
        tarjeta = Tarjeta(padre, relleno=16)
        self._encabezado(tarjeta, "calendario", "Próximas actividades", "Ver todas →",
                         lambda: self.panel.ir_a("todas"))
        if not actividades:
            tk.Label(tarjeta.interior, text="Por ahora no hay actividades abiertas.", font=tema.f(10),
                     fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", pady=8)
            return tarjeta
        for a in actividades[:3]:
            fila = tk.Frame(tarjeta.interior, bg=config.BLANCO)
            fila.pack(fill="x", pady=7)

            # Insignia con el día y el mes
            insignia = tk.Frame(fila, bg=config.ROJO_CLARO, width=58, height=58)
            insignia.pack(side="left")
            insignia.pack_propagate(False)
            tk.Label(insignia, text=f"{a['dia']:02d}", font=tema.f(16, "bold"), fg=config.ROJO,
                     bg=config.ROJO_CLARO).pack(pady=(6, 0))
            tk.Label(insignia, text=a["mes"], font=tema.f(8, "bold"), fg=config.ROJO,
                     bg=config.ROJO_CLARO).pack()

            info = tk.Frame(fila, bg=config.BLANCO)
            info.pack(side="left", padx=12)
            tk.Label(info, text=a["nombre"], font=tema.f(11, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
            tk.Label(info, text=a["lugar"], font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w")
            tk.Label(info, text=a["horario"], font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w")

            tk.Button(fila, text="Ver detalles", command=lambda x=a: self._ver_detalle(x), font=tema.f(9, "bold"),
                      fg=config.ROJO, bg=config.ROJO_CLARO, activebackground=config.ROJO_CLARO,
                      activeforeground=config.ROJO_OSCURO, bd=0, relief="flat", padx=14, pady=6,
                      cursor="hand2").pack(side="right")
            tk.Frame(tarjeta.interior, height=1, bg=config.GRIS_CLARO).pack(fill="x")
        return tarjeta

    def _tarjeta_postulaciones(self, padre, postulaciones):
        tarjeta = Tarjeta(padre, relleno=16)
        self._encabezado(tarjeta, "documento", "Mis postulaciones", "Ver todas →",
                         lambda: self.panel.ir_a("postulaciones"))
        if not postulaciones:
            tk.Label(tarjeta.interior, text="Aún no te has postulado a ninguna actividad.", font=tema.f(10),
                     fg=config.GRIS, bg=config.BLANCO).pack(anchor="w", pady=8)
            return tarjeta
        for p in postulaciones[:3]:
            fila = tk.Frame(tarjeta.interior, bg=config.BLANCO)
            fila.pack(fill="x", pady=6)
            tk.Label(fila, image=imagenes.foto_actividad(p["imagen"], 64, 48, p["color"]),
                     bg=config.BLANCO).pack(side="left")
            info = tk.Frame(fila, bg=config.BLANCO)
            info.pack(side="left", padx=12)
            tk.Label(info, text=p["nombre"], font=tema.f(10, "bold"), fg=config.NEGRO, bg=config.BLANCO).pack(anchor="w")
            tk.Label(info, text=p["fecha_texto"], font=tema.f(9), fg=config.GRIS, bg=config.BLANCO).pack(anchor="w")
            pildora(fila, p["estado"]).pack(side="right")
        return tarjeta

    def _tarjeta_donar(self, padre):
        caja = tk.Frame(padre, bg=config.ROJO_CLARO)
        tk.Label(caja, image=imagenes.icono("corazon_destellos", "rojo", 56), bg=config.ROJO_CLARO).pack(
            side="left", padx=(18, 12), pady=18)
        texto = tk.Frame(caja, bg=config.ROJO_CLARO)
        texto.pack(side="left", pady=14)
        tk.Label(texto, text="Apoya nuestra causa", font=tema.f(12, "bold"), fg=config.NEGRO,
                 bg=config.ROJO_CLARO).pack(anchor="w")
        tk.Label(texto, text="Tu donación ayuda a que más niñas y niños tengan un mejor futuro.",
                 font=tema.f(9), fg=config.NEGRO, bg=config.ROJO_CLARO, wraplength=190, justify="left").pack(anchor="w")
        tk.Button(caja, text="Donar ahora →", command=self.panel.donar, font=tema.f(10, "bold"), fg=config.BLANCO,
                  bg=config.ROJO, activebackground=config.ROJO_OSCURO, activeforeground=config.BLANCO, bd=0,
                  relief="flat", padx=16, pady=8, cursor="hand2").pack(side="right", padx=16)
        return caja

    # acciones
    def _ver_detalle(self, actividad):
        VentanaDetalleActividad(self, actividad, self._postular)

    def _postular(self, actividad):
        VentanaMotivo(self, actividad["nombre"],
                      lambda motivo: self.controlador.postular(actividad["id_actividad"], motivo),
                      self.cargar)

    def _abrir_estados(self):
        VentanaEstados(self, self.controlador.textos_estados())
