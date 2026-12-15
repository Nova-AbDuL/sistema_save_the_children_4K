# Crea la imagen de arriba del login con degradado rojo
import base64
import io
import os

from PIL import Image, ImageDraw, ImageFont, ImageOps

import config

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "imagenes")

ESCALA = 3
LANCZOS = Image.Resampling.LANCZOS


def _rgb(color_hex):
    color_hex = color_hex.lstrip("#")
    return tuple(int(color_hex[i:i + 2], 16) for i in (0, 2, 4))


def _degradado(ancho, alto):
    arriba = _rgb(config.ROJO)
    abajo = _rgb(config.ROJO_OSCURO)
    imagen = Image.new("RGB", (ancho, alto))
    dibujo = ImageDraw.Draw(imagen)
    for y in range(alto):
        avance = y / (alto - 1)
        color = tuple(int(arriba[i] + (abajo[i] - arriba[i]) * avance) for i in range(3))
        dibujo.line([(0, y), (ancho, y)], fill=color)
    return imagen


def _fondo(ancho, alto):
    for nombre in ("foto_login.jpg", "foto_login.jpeg", "foto_login.png"):
        ruta = os.path.join(CARPETA, nombre)
        if os.path.exists(ruta):
            try:
                foto = Image.open(ruta).convert("RGB")
                foto = ImageOps.fit(foto, (ancho, alto), LANCZOS)
                rojo = Image.new("RGB", (ancho, alto), _rgb(config.ROJO))
                return Image.blend(foto, rojo, 0.30)
            except OSError:
                pass

    fondo = _degradado(ancho, alto).convert("RGBA")
    capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(capa)
    dibujo.ellipse([ancho * 0.55, -alto * 0.35, ancho * 1.25, alto * 0.55], fill=(255, 255, 255, 28))
    dibujo.ellipse([-ancho * 0.25, alto * 0.05, ancho * 0.35, alto * 0.75], fill=(255, 255, 255, 20))
    return Image.alpha_composite(fondo, capa).convert("RGB")


def _fuente(tamano):
    try:
        return ImageFont.load_default(size=int(tamano))
    except TypeError:
        return ImageFont.load_default()


def _poner_logo(imagen, dibujo, cx, cy, radio):
    ruta = os.path.join(CARPETA, "logo.png")
    if os.path.exists(ruta):
        try:
            logo = Image.open(ruta).convert("RGBA")
            logo.thumbnail((int(radio * 1.4), int(radio * 1.4)), LANCZOS)
            imagen.paste(logo, (cx - logo.width // 2, cy - logo.height // 2), logo)
            return
        except OSError:
            pass
    try:
        dibujo.text((cx, cy), "MU", font=_fuente(radio * 0.7), fill=(255, 255, 255), anchor="mm")
    except ValueError:
        dibujo.text((cx - 8, cy - 5), "MU", fill=(255, 255, 255))


def crear_imagen(ancho, alto):
    w, h = ancho * ESCALA, alto * ESCALA
    imagen = _fondo(w, h)
    dibujo = ImageDraw.Draw(imagen)

    y_izquierda = h - 35 * ESCALA
    y_derecha = h - 100 * ESCALA
    dibujo.polygon([(0, y_izquierda), (w, y_derecha), (w, h), (0, h)], fill=(255, 255, 255))

    cx = w // 2
    cy = (y_izquierda + y_derecha) // 2
    radio = 52 * ESCALA
    borde = 4 * ESCALA
    dibujo.ellipse([cx - radio - borde, cy - radio - borde, cx + radio + borde, cy + radio + borde],
                   fill=(255, 255, 255))
    dibujo.ellipse([cx - radio, cy - radio, cx + radio, cy + radio], fill=_rgb(config.ROJO))
    _poner_logo(imagen, dibujo, cx, cy, radio)

    return imagen.resize((ancho, alto), LANCZOS)


def crear_cabecera(ancho, alto):
    import tkinter as tk

    memoria = io.BytesIO()
    crear_imagen(ancho, alto).save(memoria, format="PNG")
    return tk.PhotoImage(data=base64.b64encode(memoria.getvalue()))


if __name__ == "__main__":
    crear_imagen(440, 300).save("vista_previa_cabecera.png")
    print("Listo: se creó vista_previa_cabecera.png")
