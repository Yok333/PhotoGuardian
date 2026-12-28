"""Dibuja el icono de PhotoGuardian: un escudo azul con una marca blanca.

Genera icono.ico (varios tamaños, para Windows) y escudo.png (para el
instalador). Uso: python crear_icono.py
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent


def _puntos_escudo():
    """Contorno del escudo, en fracciones de 0 a 1 (x, y)."""
    puntos = []
    # Esquina superior izquierda redondeada.
    for i in range(11):
        angulo = math.pi + (math.pi / 2) * i / 10
        puntos.append((0.24 + 0.10 * math.cos(angulo),
                       0.20 + 0.10 * math.sin(angulo)))
    # Esquina superior derecha redondeada.
    for i in range(11):
        angulo = 1.5 * math.pi + (math.pi / 2) * i / 10
        puntos.append((0.76 + 0.10 * math.cos(angulo),
                       0.20 + 0.10 * math.sin(angulo)))
    # Lado derecho hasta la punta de abajo.
    for i in range(1, 21):
        t = i / 20
        x = (1 - t) ** 2 * 0.86 + 2 * (1 - t) * t * 0.86 + t ** 2 * 0.50
        y = (1 - t) ** 2 * 0.46 + 2 * (1 - t) * t * 0.74 + t ** 2 * 0.93
        puntos.append((x, y))
    # Lado izquierdo, de la punta hacia arriba.
    for i in range(1, 21):
        t = i / 20
        x = (1 - t) ** 2 * 0.50 + 2 * (1 - t) * t * 0.14 + t ** 2 * 0.14
        y = (1 - t) ** 2 * 0.93 + 2 * (1 - t) * t * 0.74 + t ** 2 * 0.46
        puntos.append((x, y))
    return puntos


def dibujar_escudo(tamano=256):
    """Devuelve una imagen RGBA de tamano x tamano con el escudo."""
    lado = max(tamano, 64) * 4
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    puntos = [(x * lado, y * lado) for x, y in _puntos_escudo()]

    mascara = Image.new("L", (lado, lado), 0)
    ImageDraw.Draw(mascara).polygon(puntos, fill=255)

    # Degradado vertical: azul arriba, cian abajo.
    degradado = Image.new("RGBA", (lado, lado))
    pincel = ImageDraw.Draw(degradado)
    arriba = (29, 78, 216)
    abajo = (34, 211, 238)
    for y in range(lado):
        t = y / (lado - 1)
        color = tuple(round(arriba[i] + (abajo[i] - arriba[i]) * t)
                      for i in range(3)) + (255,)
        pincel.line([(0, y), (lado, y)], fill=color)
    imagen.paste(degradado, (0, 0), mascara)

    dibujo = ImageDraw.Draw(imagen)
    # Borde blanco.
    dibujo.line(puntos + [puntos[0]], fill=(255, 255, 255, 245),
                width=max(2, round(lado * 0.045)), joint="curve")
    # Marca de verificación blanca.
    marca = [(x * lado, y * lado)
             for x, y in ((0.33, 0.50), (0.45, 0.62), (0.68, 0.37))]
    ancho = max(2, round(lado * 0.075))
    dibujo.line(marca, fill=(255, 255, 255, 255), width=ancho, joint="curve")
    radio = ancho / 2
    for x, y in (marca[0], marca[-1]):
        dibujo.ellipse((x - radio, y - radio, x + radio, y + radio),
                       fill=(255, 255, 255, 255))

    return imagen.resize((tamano, tamano), Image.Resampling.LANCZOS)


def main():
    grande = dibujar_escudo(256)
    grandes = [dibujar_escudo(t) for t in (256, 128, 64, 48, 32, 24, 16)]
    grande.save(AQUI / "icono.ico", format="ICO", append_images=grandes[1:])
    grande.save(AQUI / "escudo.png")
    print("Icono creado: icono.ico y escudo.png")


if __name__ == "__main__":
    main()
