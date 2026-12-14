
#!/usr/bin/env python3

import os
import sys
import time
import random
import argparse
import subprocess

from pathlib import Path

import wiringpi
import spidev

from st7789_ec11 import ST7789, ST7789Graphics, color565
import vga2_fonts_8x16 as font16


# --------------------------------------------------
# Configuracion TFT ST7789 - Orange Pi Zero 3
# --------------------------------------------------

PIN_DC = 16
PIN_RST = 13

WIDTH = 320
HEIGHT = 240

SPI_BUS = 1
SPI_DEVICE = 1
SPI_SPEED = 20_000_000

PAUSA = 3

SALIDA = "/tmp/salida.png"

EXTENSIONES = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
}


# --------------------------------------------------
# Adaptar imagen a 320x240 usando ImageMagick
# --------------------------------------------------

def adaptar_imagen(entrada):

    comando = [
        "convert",
        str(entrada),
        "-auto-orient",
        "-background", "black",
        "-alpha", "remove",
        "-alpha", "off",
        "-resize", "320x240",
        "-gravity", "center",
        "-extent", "320x240",
        "-depth", "8",
        "-interlace", "none",
        "PNG24:" + SALIDA
    ]

    subprocess.run(
        comando,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


# --------------------------------------------------
# Obtener imagenes de la carpeta
# --------------------------------------------------

def obtener_imagenes(carpeta):

    imagenes = [
        archivo
        for archivo in carpeta.iterdir()
        if archivo.is_file()
        and archivo.suffix.lower() in EXTENSIONES
    ]

    return imagenes


# --------------------------------------------------
# Programa principal
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Visor aleatorio de imagenes para TFT ST7789"
    )

    parser.add_argument(
        "carpeta",
        help="Carpeta donde se encuentran las imagenes"
    )

    args = parser.parse_args()

    carpeta = Path(args.carpeta).expanduser().resolve()

    if not carpeta.is_dir():
        print(f"Error: la carpeta no existe: {carpeta}")
        sys.exit(1)

    imagenes = obtener_imagenes(carpeta)

    if not imagenes:
        print("No se encontraron imagenes.")
        sys.exit(1)

    print(f"Carpeta: {carpeta}")
    print(f"Imagenes encontradas: {len(imagenes)}")
    print("Iniciando TFT...")

    # SPI
    spi = spidev.SpiDev()
    spi.open(SPI_BUS, SPI_DEVICE)
    spi.mode = 0
    spi.max_speed_hz = SPI_SPEED

    wiringpi.wiringPiSetup()

    # TFT
    lcd = ST7789(
        spi,
        cs=None,
        dc=PIN_DC,
        rst=PIN_RST,
        width=WIDTH,
        height=HEIGHT,
        rotation=1,
        invert=False,
        bgr=False,
        gpio=wiringpi
    )

    gfx = ST7789Graphics(
        lcd,
        background=color565(0, 0, 0)
    )

    BLACK = color565(0, 0, 0)

    gfx.fill(BLACK)
    gfx.show()

    try:

        while True:

            # Barajar las imagenes para cada ciclo
            random.shuffle(imagenes)

            for imagen in imagenes:

                try:

                    print(f"Mostrando: {imagen.name}")

                    # Adaptar la imagen
                    adaptar_imagen(imagen)

                    # Mostrar en el TFT
                    gfx.fill(BLACK)
                    gfx.draw_png(SALIDA, 0, 0)
                    gfx.show()

                    # Pausa de 3 segundos
                    time.sleep(PAUSA)

                except subprocess.CalledProcessError:
                    print(f"Error convirtiendo: {imagen.name}")

                except Exception as e:
                    print(f"Error mostrando {imagen.name}: {e}")

    except KeyboardInterrupt:

        print("\nVisor detenido por el usuario.")

    finally:

        lcd.close()
        spi.close()


if __name__ == "__main__":
    main()
