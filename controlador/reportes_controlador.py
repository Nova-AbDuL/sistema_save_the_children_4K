# CONTROLADOR del módulo "Reportes" del administrador.
# Cada reporte se puede ver en pantalla y exportar a un archivo CSV (se abre con Excel o LibreOffice).
# Reglas: solo un administrador; las fechas del período son opcionales (DD/MM/AAAA) y
# "Desde" no puede ser después de "Hasta". Las donaciones rechazadas y pendientes NO cuentan.
# No usa tkinter.

import csv
from datetime import date

from mysql.connector import Error as ErrorMySQL

import config
from modelo import reporte_modelo as modelo
from utilidades import formatos, sesion, validaciones as val
from utilidades.respuesta import Respuesta

# (clave, nombre, para qué sirve, qué fecha filtra)
REPORTES = [
    ("horas", "Horas por voluntario", "Cuántas horas y actividades hizo cada voluntario.", "fecha de la actividad"),
    ("actividades", "Participación por actividad", "Cuántos asistieron, faltaron o justificaron en cada actividad.",
     "fecha de la actividad"),
    ("dinero", "Donaciones en dinero", "Lo recibido por mes y moneda (solo donaciones confirmadas).",
     "fecha de la donación"),
    ("especie", "Donaciones en especie", "Cantidad por tipo y estado del recojo (solo confirmadas).",
     "fecha de la donación"),
    ("estados", "Voluntarios por estado", "Cuántos voluntarios hay aprobados, pendientes, rechazados e inactivos.",
     "fecha de registro"),
    ("retencion", "Asistencia por sesión", "Tasa de asistencia de cada actividad finalizada (con al menos 5 asistencias marcadas) y su modelo lineal.",
     "fecha de la actividad"),
]

META_ASISTENCIA = 60      # % mínimo de asistencia que se espera en cada sesión
ESTADOS_VOLUNTARIO = [("aprobado", "Aprobados"), ("pendiente", "Pendientes"), ("rechazado", "Rechazados"),
                      ("inactivo", "Inactivos")]

ESTADOS_ACTIVIDAD = {"programada": "Programada", "en_curso": "En curso", "finalizada": "Finalizada",
                     "cancelada": "Cancelada"}
TIPOS_ESPECIE = {"ropa": "Ropa", "alimentos": "Alimentos", "insumos": "Insumos", "otro": "Otro"}

# Columnas de cada reporte: (título, ancho, alineación "w" izquierda o "e" derecha)
COLUMNAS = {
    "horas": [("Voluntario", 230, "w"), ("Cédula", 90, "w"), ("Actividades", 90, "e"), ("Horas", 80, "e"),
              ("Faltas", 70, "e")],
    "actividades": [("Actividad", 220, "w"), ("Fecha", 100, "w"), ("Estado", 90, "w"), ("Cupo", 55, "e"),
                    ("Aceptados", 80, "e"), ("Presentes", 80, "e"), ("Ausentes", 75, "e"),
                    ("Justificadas", 90, "e"), ("Horas", 70, "e")],
    "dinero": [("Mes", 100, "w"), ("Moneda", 80, "w"), ("Donaciones", 100, "e"), ("Total", 130, "e")],
    "especie": [("Tipo", 140, "w"), ("Donaciones", 100, "e"), ("Con recojo", 100, "e"), ("Recogidos", 100, "e"),
                ("Por recoger", 100, "e")],
    "estados": [("Estado", 160, "w"), ("Voluntarios", 110, "e"), ("Porcentaje", 110, "e")],
    "retencion": [("Sesión (t)", 80, "e"), ("Actividad", 230, "w"), ("Fecha", 100, "w"),
                  ("Con asistencia", 110, "e"), ("Presentes", 90, "e"), ("Tasa", 80, "e")],
}

MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                "octubre", "noviembre", "diciembre"]


def _horas(valor):
    return f"{float(valor):.1f}"


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error), tipo="error")


class ReportesControlador:
    def _es_admin(self):
        usuario = sesion.obtener()
        return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR

    @staticmethod
    def _sin_permiso():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede ver los reportes.")

    def lista(self):
        return REPORTES

    def _periodo(self, desde, hasta):
        """Devuelve (desde_iso, hasta_iso, errores)."""
        errores = {}
        desde_iso, error = val.validar_fecha_filtro(desde)
        if error:
            errores["desde"] = str(error)
        hasta_iso, error = val.validar_fecha_filtro(hasta)
        if error:
            errores["hasta"] = str(error)
        if not errores and desde_iso and hasta_iso and desde_iso > hasta_iso:
            errores["desde"] = "\"Desde\" no puede ser después de \"Hasta\"."
        return desde_iso, hasta_iso, errores

    # ---------- Generar ----------
    def generar(self, clave, desde="", hasta=""):
        """datos = {"titulo", "columnas": [(título, ancho, alineación)], "filas": [[texto,...]], "resumen"}"""
        if not self._es_admin():
            return self._sin_permiso()
        if clave not in COLUMNAS:
            return Respuesta(False, "Reporte desconocido", "Ese reporte no existe.")
        desde_iso, hasta_iso, errores = self._periodo(desde, hasta)
        if errores:
            return Respuesta(False, "Revisa las fechas", " ".join(errores.values()), errores=errores)
        grafico = None          # solo algunos reportes traen gráfico
        try:
            if clave == "horas":
                filas, resumen = self._horas(modelo.horas_por_voluntario(desde_iso, hasta_iso))
            elif clave == "actividades":
                filas, resumen = self._actividades(modelo.participacion_por_actividad(desde_iso, hasta_iso))
            elif clave == "dinero":
                filas, resumen = self._dinero(modelo.donaciones_dinero(desde_iso, hasta_iso))
            elif clave == "especie":
                filas, resumen = self._especie(modelo.donaciones_especie(desde_iso, hasta_iso))
            elif clave == "estados":
                filas, resumen, grafico = self._estados(modelo.voluntarios_por_estado(desde_iso, hasta_iso))
            else:
                filas, resumen, grafico = self._retencion(modelo.asistencia_por_sesion(desde_iso, hasta_iso))
        except ErrorMySQL as error:
            return _error_bd(error)
        nombre = next(r[1] for r in REPORTES if r[0] == clave)
        return Respuesta(True, datos={"titulo": nombre, "columnas": COLUMNAS[clave], "filas": filas,
                                      "resumen": resumen or "No hay datos en ese período.",
                                      "grafico": grafico})

    @staticmethod
    def _horas(datos):
        filas = [[d["nombre"].strip(), d["cedula"], int(d["actividades"]), _horas(d["horas"]), int(d["faltas"])]
                 for d in datos]
        if not filas:
            return [], ""
        total = sum(float(d["horas"]) for d in datos)
        return filas, f"{len(filas)} voluntarios · {total:.1f} horas en total"

    @staticmethod
    def _actividades(datos):
        filas = [[d["nombre"], formatos.fecha_corta(d["fecha"]), ESTADOS_ACTIVIDAD[d["estado"]], d["cupo"],
                  int(d["aceptados"]), int(d["presentes"]), int(d["ausentes"]), int(d["justificadas"]),
                  _horas(d["horas"])] for d in datos]
        if not filas:
            return [], ""
        presentes = sum(int(d["presentes"]) for d in datos)
        horas = sum(float(d["horas"]) for d in datos)
        return filas, f"{len(filas)} actividades · {presentes} asistencias · {horas:.1f} horas de voluntariado"

    @staticmethod
    def _dinero(datos):
        filas = []
        for d in datos:
            anio, mes = d["mes"].split("-")
            filas.append([f"{MESES_LARGOS[int(mes) - 1].capitalize()} {anio}", d["moneda"], int(d["cantidad"]),
                          f"{float(d['total']):,.2f}"])
        if not filas:
            return [], ""
        por_moneda = {}
        for d in datos:
            suma, cantidad = por_moneda.get(d["moneda"], (0, 0))
            por_moneda[d["moneda"]] = (suma + float(d["total"]), cantidad + int(d["cantidad"]))
        return filas, " · ".join(f"{moneda} {suma:,.2f} ({cantidad} {'donación' if cantidad == 1 else 'donaciones'})"
                                 for moneda, (suma, cantidad) in sorted(por_moneda.items()))

    @staticmethod
    def _especie(datos):
        filas = [[TIPOS_ESPECIE[d["tipo"]], int(d["cantidad"]), int(d["con_recojo"]), int(d["recogidos"]),
                  int(d["por_recoger"])] for d in datos]
        if not filas:
            return [], ""
        return filas, f"{sum(int(d['cantidad']) for d in datos)} donaciones en especie"

    @staticmethod
    def _estados(datos):
        """Barras: voluntarios por estado con su porcentaje. Los inactivos solo salen si hay."""
        cantidades = {d["estado"]: int(d["cantidad"]) for d in datos}
        total = sum(cantidades.values())
        if total == 0:
            return [], "", None
        elegidos = [(clave, nombre) for clave, nombre in ESTADOS_VOLUNTARIO
                    if cantidades.get(clave, 0) > 0 or clave != "inactivo"]
        filas, barras = [], []
        for clave, nombre in elegidos:
            n = cantidades.get(clave, 0)
            porcentaje = f"{n * 100 / total:.1f} %"
            filas.append([nombre, n, porcentaje])
            barras.append({"estado": clave, "etiqueta": nombre, "valor": n, "texto": f"{n}  ({porcentaje})"})
        grafico = {"tipo": "barras", "titulo": f"Voluntarios registrados según estado (V = {total})",
                   "eje_y": "Cantidad de voluntarios", "barras": barras}
        return filas, f"{total} voluntarios registrados", grafico

    @staticmethod
    def _numero(valor):
        """5.0 -> '5', 5.25 -> '5.25' (sin ceros de sobra)."""
        return f"{valor:.2f}".rstrip("0").rstrip(".")

    def _retencion(self, datos):
        """Líneas: tasa de asistencia por sesión + recta de mínimos cuadrados f(t) = m·t + b."""
        if not datos:
            return [], "", None
        puntos, filas = [], []
        for t, d in enumerate(datos, start=1):
            marcados, presentes = int(d["marcados"]), int(d["presentes"])
            tasa = presentes * 100 / marcados
            puntos.append((t, tasa))
            filas.append([t, d["nombre"], formatos.fecha_corta(d["fecha"]), marcados, presentes, f"{tasa:.1f} %"])
        n = len(puntos)
        grafico = {"tipo": "lineas", "titulo": "Retención de voluntarios por sesión",
                   "eje_x": "Número de sesión (t)", "eje_y": "Tasa de asistencia f(t) (%)",
                   "puntos": puntos, "meta": META_ASISTENCIA, "recta": None, "cruce": None, "proyeccion": None,
                   "x_max": max(n + 2, 5)}
        if n < 2:
            return filas, "Se necesitan al menos 2 sesiones para calcular el modelo lineal.", grafico

        sx = sum(t for t, _ in puntos)
        sy = sum(y for _, y in puntos)
        sxx = sum(t * t for t, _ in puntos)
        sxy = sum(t * y for t, y in puntos)
        m = (n * sxy - sx * sy) / (n * sxx - sx * sx)
        b = (sy - m * sx) / n
        formula = f"f(t) = {'−' if m < 0 else ''}{self._numero(abs(m))}t {'+' if b >= 0 else '−'} {self._numero(abs(b))}"
        resumen = f"{n} sesiones · modelo lineal {formula}"

        siguiente = n + 1
        grafico["recta"] = (m, b)
        grafico["formula"] = formula
        grafico["proyeccion"] = (siguiente, m * siguiente + b,
                                 f"Proyección sesión {siguiente}: {max(min(m * siguiente + b, 100), 0):.0f} %")
        if m < 0:
            t_meta = (META_ASISTENCIA - b) / m
            if t_meta > 0:
                grafico["x_max"] = max(grafico["x_max"], int(t_meta) + 2)
                grafico["cruce"] = (t_meta, META_ASISTENCIA, f"t = {self._numero(round(t_meta, 1))}\nf = {META_ASISTENCIA} %")
                if t_meta > n:
                    resumen += f" · llegaría a la meta de {META_ASISTENCIA} % en la sesión {t_meta:.1f}"
        return filas, resumen, grafico

    # ---------- Exportar ----------
    def nombre_sugerido(self, clave):
        return f"reporte_{clave}_{date.today().isoformat()}.csv"

    def exportar(self, clave, desde, hasta, ruta):
        """Guarda el reporte como CSV en la ruta elegida y lo anota en la bitácora."""
        respuesta = self.generar(clave, desde, hasta)
        if not respuesta.ok:
            return respuesta
        ruta = ruta.strip()
        if ruta == "":
            return Respuesta(False, "Sin archivo", "Elige dónde guardar el archivo.")
        if not ruta.lower().endswith(".csv"):
            ruta += ".csv"
        d = respuesta.datos
        try:
            # utf-8-sig: así Excel muestra bien las tildes
            with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
                escritor = csv.writer(archivo)
                escritor.writerow([d["titulo"]])
                if desde.strip() or hasta.strip():
                    escritor.writerow(["Período", f"{desde.strip() or 'inicio'} a {hasta.strip() or 'hoy'}"])
                escritor.writerow([c[0] for c in d["columnas"]])
                escritor.writerows(d["filas"])
                escritor.writerow([])
                escritor.writerow([d["resumen"]])
        except OSError as error:
            return Respuesta(False, "No se pudo guardar", "No se pudo escribir el archivo.\n\nDetalle: " + str(error),
                             tipo="error")
        admin = sesion.obtener()
        try:
            modelo.anotar_bitacora(admin["id_usuario"], "Exportar reporte",
                                   f"{admin['usuario']} exportó el reporte \"{d['titulo']}\"")
        except ErrorMySQL as error:
            return _error_bd(error)
        return Respuesta(True, "Reporte guardado", "El archivo se guardó en:\n" + ruta, tipo="info")
