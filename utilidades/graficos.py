# Gráficos sencillos dibujados con tk.Canvas (sin instalar nada). Solo DIBUJAN lo que el controlador
# les entrega: no consultan la base ni calculan reglas.
#   spec["tipo"] == "barras": barras con su texto encima
#   spec["tipo"] == "lineas": puntos, recta del modelo, meta, cruce y proyección

import math
import tkinter as tk

import config
from utilidades import tema

COLOR_ESTADO = {"aprobado": "#4E9A2A", "pendiente": "#E8A317", "rechazado": "#DA291C", "inactivo": "#6B6B6B"}
AZUL = "#2B5C8A"
EJE = "#232323"
REJILLA = "#E6E6E3"


def _paso_agradable(maximo, marcas=5):
    """Un paso de eje 'redondo' (1, 2, 5, 10...) para que haya unas 5 marcas."""
    crudo = max(maximo, 1) / marcas
    base = 10 ** math.floor(math.log10(crudo))
    for factor in (1, 2, 5, 10):
        if crudo <= factor * base:
            return factor * base
    return 10 * base


class Grafico(tk.Canvas):
    def __init__(self, padre, alto=300, **kw):
        super().__init__(padre, height=alto, bg=config.BLANCO, highlightthickness=0, **kw)
        self.spec = None
        self.bind("<Configure>", lambda e: self._dibujar())

    def mostrar(self, spec):
        self.spec = spec
        self._dibujar()

    # ---------- base ----------
    def _dibujar(self):
        self.delete("all")
        if not self.spec:
            return
        self.ancho, self.alto = self.winfo_width(), self.winfo_height()
        if self.ancho < 120 or self.alto < 120:
            return
        self.izq, self.der, self.arr, self.aba = 62, 24, 40, 44
        self.create_text(self.ancho / 2, 18, text=self.spec["titulo"], font=tema.f(11, "bold"), fill=config.NEGRO)
        if self.spec["tipo"] == "barras":
            self._barras()
        else:
            self._lineas()

    def _ejes(self, y_max, paso_y, etiqueta_y, etiqueta_x=""):
        """Rejilla horizontal, marcas del eje Y y los dos ejes. Devuelve una función valor -> pixel Y."""
        alto_util = self.alto - self.arr - self.aba

        def py(v):
            return self.arr + alto_util * (1 - v / y_max)
        v = 0
        while v <= y_max + 1e-9:
            self.create_line(self.izq, py(v), self.ancho - self.der, py(v), fill=REJILLA)
            self.create_text(self.izq - 8, py(v), text=f"{v:g}", anchor="e", font=tema.f(8), fill=config.NEGRO)
            v += paso_y
        self.create_line(self.izq, self.arr, self.izq, self.alto - self.aba, fill=EJE)
        self.create_line(self.izq, self.alto - self.aba, self.ancho - self.der, self.alto - self.aba, fill=EJE)
        self.create_text(14, (self.arr + self.alto - self.aba) / 2, text=etiqueta_y, angle=90,
                         font=tema.f(8), fill=config.GRIS)
        if etiqueta_x:
            self.create_text((self.izq + self.ancho - self.der) / 2, self.alto - 10, text=etiqueta_x,
                             font=tema.f(8), fill=config.GRIS)
        return py

    # ---------- barras ----------
    def _barras(self):
        barras = self.spec["barras"]
        maximo = max([b["valor"] for b in barras] + [1])
        paso = _paso_agradable(maximo * 1.15)
        y_max = paso * math.ceil(maximo * 1.15 / paso)
        py = self._ejes(y_max, paso, self.spec["eje_y"])
        ancho_util = self.ancho - self.izq - self.der
        hueco = ancho_util / len(barras)
        for i, b in enumerate(barras):
            centro = self.izq + hueco * (i + 0.5)
            mitad = min(hueco * 0.3, 70)
            self.create_rectangle(centro - mitad, py(b["valor"]), centro + mitad, py(0),
                                  fill=COLOR_ESTADO.get(b["estado"], AZUL), outline="")
            self.create_text(centro, py(b["valor"]) - 10, text=b["texto"], font=tema.f(9, "bold"), fill=config.NEGRO)
            self.create_text(centro, self.alto - self.aba + 16, text=b["etiqueta"], font=tema.f(9), fill=config.NEGRO)

    # ---------- líneas ----------
    def _lineas(self):
        s = self.spec
        x_max = s["x_max"]
        py = self._ejes(100, 20, s["eje_y"], s["eje_x"])
        ancho_util = self.ancho - self.izq - self.der

        def px(x):
            return self.izq + ancho_util * x / x_max
        paso_x = max(1, math.ceil(x_max / 12))
        for x in range(0, x_max + 1, paso_x):
            self.create_line(px(x), self.alto - self.aba, px(x), self.alto - self.aba + 4, fill=EJE)
            self.create_text(px(x), self.alto - self.aba + 14, text=str(x), font=tema.f(8), fill=config.NEGRO)

        # meta (línea punteada)
        self.create_line(px(0), py(s["meta"]), px(x_max), py(s["meta"]), fill=config.GRIS, dash=(5, 4))

        # recta del modelo, recortada para que no salga del cuadro (0 a 100 %)
        if s["recta"]:
            m, b = s["recta"]
            extremos = [0, x_max]
            if m != 0:
                extremos += [(0 - b) / m, (100 - b) / m]
            xs = sorted(x for x in extremos if 0 <= x <= x_max and -0.001 <= m * x + b <= 100.001)
            if len(xs) >= 2:
                self.create_line(px(xs[0]), py(m * xs[0] + b), px(xs[-1]), py(m * xs[-1] + b),
                                 fill=config.ROJO, width=3)

        # datos observados
        for x, y in s["puntos"]:
            self.create_oval(px(x) - 5, py(y) - 5, px(x) + 5, py(y) + 5, fill=AZUL, outline="")

        # proyección (círculo hueco) y cruce con la meta (rombo)
        if s["proyeccion"]:
            x, y, texto = s["proyeccion"]
            if 0 <= y <= 100 and x <= x_max:
                self.create_oval(px(x) - 5, py(y) - 5, px(x) + 5, py(y) + 5, outline=config.ROJO, fill=config.BLANCO,
                                 width=2)
            self.create_text(px(min(x, x_max)) + 8, py(max(min(y, 100), 0)) + 22, text=texto, anchor="w",
                             font=tema.f(9), fill=config.NEGRO)
        if s["cruce"]:
            x, y, texto = s["cruce"]
            cx, cy = px(x), py(y)
            self.create_polygon(cx, cy - 6, cx + 6, cy, cx, cy + 6, cx - 6, cy, fill=config.ROJO, outline="")
            self.create_text(cx + 10, cy - 34, text=texto, anchor="w", font=tema.f(9), fill=config.NEGRO)

        # leyenda abajo a la izquierda (ahí la recta ya no pasa)
        leyenda = []
        if s["recta"]:
            leyenda.append((config.ROJO, f"Modelo lineal  {s['formula']}", "linea"))
        leyenda += [(AZUL, "Datos observados", "punto"),
                    (config.GRIS, f"Meta mínima de asistencia ({s['meta']} %)", "meta")]
        y0 = self.alto - self.aba - 12 - 18 * (len(leyenda) - 1)
        for i, (color, texto, forma) in enumerate(leyenda):
            y = y0 + 18 * i
            x = self.izq + 14
            if forma == "punto":
                self.create_oval(x + 8, y - 4, x + 16, y + 4, fill=color, outline="")
            else:
                self.create_line(x, y, x + 24, y, fill=color, width=3 if forma == "linea" else 1,
                                 dash=(5, 4) if forma == "meta" else ())
            self.create_text(x + 32, y, text=texto, anchor="w", font=tema.f(8), fill=config.NEGRO)
