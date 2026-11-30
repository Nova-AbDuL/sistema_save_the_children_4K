# Carga imágenes para tkinter: íconos, fotos de actividades y la ilustración
# tkinter solo muestra PhotoImage y se crean con Pillow
# Se guarda cada imagen en _guardadas porque si Python la olvida sale en blanco

import math
import os

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk

import config

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "imagenes")
LANCZOS = Image.Resampling.LANCZOS

_guardadas = {}


def _rgb(color_hex):
    color_hex = color_hex.lstrip("#")
    if len(color_hex) == 3:  # quita el # del color
        color_hex = "".join(c * 2 for c in color_hex)
    return tuple(int(color_hex[i:i + 2], 16) for i in (0, 2, 4))


def icono(nombre, color="rojo", tamano=24):
    """Ícono de la carpeta imagenes/iconos, color rojo o blanco"""
    clave = ("icono", nombre, color, tamano)
    if clave not in _guardadas:
        ruta = os.path.join(CARPETA, "iconos", f"{nombre}_{color}.png")
        try:
            imagen = Image.open(ruta).convert("RGBA").resize((tamano, tamano), LANCZOS)
        except OSError:
            imagen = Image.new("RGBA", (tamano, tamano), (0, 0, 0, 0))  # sin archivo, espacio vacío
        _guardadas[clave] = ImageTk.PhotoImage(imagen)
    return _guardadas[clave]


def _fuente_cursiva(tamano):
    """Letra de la frase de la ilustración, si falta usa una cursiva del sistema"""
    for ruta in (os.path.join(CARPETA, "fuentes", "NothingYouCouldDo-Regular.ttf"), "DejaVuSans-Oblique.ttf"):
        try:
            return ImageFont.truetype(ruta, tamano)
        except OSError:
            continue
    return ImageFont.load_default()


def _dibujar_frase(imagen):
    """Escribe la frase en rojo abajo a la derecha
    Se dibuja dentro de la imagen al doble de tamaño para que salga suave"""
    escala = 2
    grande = imagen.resize((imagen.width * escala, imagen.height * escala), LANCZOS)
    dibujo = ImageDraw.Draw(grande)
    rojo = _rgb(config.ROJO) + (255,)
    fuente = _fuente_cursiva(66 * escala)
    texto = "Juntos por la niñez"
    ancho_texto = dibujo.textlength(texto, font=fuente)
    x = grande.width - ancho_texto - 50 * escala
    y = 176 * escala
    dibujo.text((x, y), texto, font=fuente, fill=rojo, stroke_width=int(1.6 * escala), stroke_fill=rojo)
    puntos = []
    for i in range(41):
        avance = i / 40
        px = x + ancho_texto * (0.18 + 0.80 * avance)
        py = y + fuente.size * 1.12 - math.sin(avance * math.pi * 0.9) * 10 * escala - avance * 8 * escala
        puntos.append((px, py))
    dibujo.line(puntos, fill=rojo, width=4 * escala, joint="curve")
    return grande


def ilustracion(ancho):
    """Niños y colinas con la frase, achicada al ancho pedido"""
    clave = ("ilustracion", ancho)
    if clave not in _guardadas:
        ruta = os.path.join(CARPETA, "ninos_colinas.png")
        try:
            imagen = Image.open(ruta).convert("RGBA")
        except OSError:
            return None
        imagen = _dibujar_frase(imagen)
        alto = int(imagen.height * ancho / imagen.width)
        _guardadas[clave] = ImageTk.PhotoImage(imagen.resize((ancho, alto), LANCZOS))
    return _guardadas[clave]


def logo(alto, blanco=False):
    """Logo de la organización, con blanco=True busca primero logo_blanco.png
    Devuelve None si no existe"""
    clave = ("logo", alto, blanco)
    if clave not in _guardadas:
        nombres = ["logo_blanco.png", "logo.png"] if blanco else ["logo.png"]
        imagen = None
        for nombre in nombres:
            try:
                imagen = Image.open(os.path.join(CARPETA, nombre)).convert("RGBA")
                break
            except OSError:
                continue
        if imagen is None:
            _guardadas[clave] = None
        else:
            ancho = int(imagen.width * alto / imagen.height)
            _guardadas[clave] = ImageTk.PhotoImage(imagen.resize((ancho, alto), LANCZOS))
    return _guardadas[clave]


def _con_esquinas_redondas(imagen, radio):
    mascara = Image.new("L", imagen.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, imagen.width - 1, imagen.height - 1], radio, fill=255)
    imagen = imagen.convert("RGBA")
    imagen.putalpha(mascara)
    return imagen


def foto_actividad(archivo, ancho, alto, color_hex="#DA291C"):
    """Foto de la carpeta imagenes/actividades
    Si no existe dibuja un recuadro de color para que no quede vacío"""
    clave = ("foto", archivo, ancho, alto, color_hex)
    if clave not in _guardadas:
        imagen = None
        if archivo:
            try:
                imagen = ImageOps.fit(Image.open(os.path.join(CARPETA, "actividades", archivo)).convert("RGB"),
                                      (ancho, alto), LANCZOS)
            except OSError:
                imagen = None
        if imagen is None:
            imagen = Image.new("RGB", (ancho, alto), _rgb(color_hex))
            capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
            ImageDraw.Draw(capa).ellipse([ancho * 0.45, -alto * 0.3, ancho * 1.2, alto * 0.7], fill=(255, 255, 255, 40))
            imagen = Image.alpha_composite(imagen.convert("RGBA"), capa)
        _guardadas[clave] = ImageTk.PhotoImage(_con_esquinas_redondas(imagen, 14))
    return _guardadas[clave]
