
#!/usr/bin/env python3

import sys
import time
import random
import subprocess
from pathlib import Path

import wiringpi
import spidev

from st7789_ec11 import ST7789, ST7789Graphics, EC11, color565
import vga2_fonts_8x16 as font16


# ==================================================
# CONFIGURACION
# ==================================================

WIDTH = 320
HEIGHT = 240

PIN_DC = 16
PIN_RST = 13

PIN_A = 2
PIN_B = 10
PIN_PUSH = 4
PIN_K0 = 3

SPI_BUS = 1
SPI_DEVICE = 1
SPI_SPEED = 20_000_000

PAUSA_INICIAL = 3

SALIDA = "/tmp/salida.png"

EXTENSIONES = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp"
}

BLACK = color565(0, 0, 0)
WHITE = color565(255, 255, 255)
BLUE = color565(20, 90, 240)
YELLOW = color565(255, 220, 0)


# ==================================================
# INICIALIZACION
# ==================================================

wiringpi.wiringPiSetup()

spi = spidev.SpiDev()
spi.open(SPI_BUS, SPI_DEVICE)
spi.mode = 0
spi.max_speed_hz = SPI_SPEED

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
    background=BLACK
)

encoder = EC11(
    PIN_A,
    PIN_B,
    sw=PIN_PUSH,
    key0=PIN_K0,
    gpio=wiringpi
)


# ==================================================
# UTILIDADES TFT
# ==================================================

def limpiar():
    gfx.fill(BLACK)


def texto(txt, x, y, color=WHITE):
    gfx.draw_text(
        str(txt),
        x,
        y,
        font16,
        color
    )


def actualizar():
    gfx.show()


def dibujar_lineas(lineas, color=WHITE):
    limpiar()

    for i, linea in enumerate(lineas):
        texto(linea, 5, i * 16, color)

    actualizar()


# ==================================================
# ENCODER
# ==================================================

def leer_encoder():
    """
    Devuelve:
      movimiento: -1, 0, +1
      pulsado: pulsacion encoder
      cancelar: pulsacion K0
    """

    steps, pressed = encoder.poll()
    cancelar = encoder.poll_key0()

    # Normalizar pasos por si poll devuelve
    # mas de un detente en una llamada.
    if steps > 0:
        movimiento = 1
    elif steps < 0:
        movimiento = -1
    else:
        movimiento = 0

    return movimiento, pressed, cancelar


def esperar_evento():
    while True:
        movimiento, pulsado, cancelar = leer_encoder()

        if movimiento or pulsado or cancelar:
            return movimiento, pulsado, cancelar

        time.sleep(0.005)


# ==================================================
# IMAGE MAGICK
# ==================================================

def adaptar_imagen(imagen):

    comando = [
        "convert",
        str(imagen),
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


def mostrar_imagen(imagen):

    adaptar_imagen(imagen)

    gfx.fill(BLACK)
    gfx.draw_png(SALIDA, 0, 0)
    gfx.show()


# ==================================================
# ARCHIVOS Y CARPETAS
# ==================================================

def listar_imagenes(carpeta):

    try:
        return sorted(
            [
                p for p in Path(carpeta).iterdir()
                if p.is_file()
                and p.suffix.lower() in EXTENSIONES
            ],
            key=lambda p: p.name.lower()
        )

    except (PermissionError, OSError):
        return []


def listar_directorios(carpeta):

    try:
        return sorted(
            [
                p for p in Path(carpeta).iterdir()
                if p.is_dir()
            ],
            key=lambda p: p.name.lower()
        )

    except (PermissionError, OSError):
        return []


# ==================================================
# MENU DURACION
# ==================================================

def menu_duracion(pausa):

    valor = pausa

    while True:

        limpiar()

        texto("AJUSTAR DURACION", 40, 10, YELLOW)

        texto("Pausa entre imagenes:", 10, 55)

        texto(f"{valor} segundos", 80, 90, BLUE)

        texto("Girar: cambiar", 10, 150)
        texto("Pulsar: aceptar", 10, 175)
        texto("K0: cancelar", 10, 205)

        actualizar()

        movimiento, pulsado, cancelar = esperar_evento()

        if cancelar:
            return None

        if movimiento:
            valor += movimiento
            valor = max(1, min(3600, valor))

        if pulsado:
            return valor


# ==================================================
# MENU CARPETA
# ==================================================

def menu_carpeta(carpeta_inicial):

    actual = Path(carpeta_inicial).resolve()
    seleccion = 0

    while True:

        directorios = listar_directorios(actual)

        opciones = [
            ("ACEPTAR ESTA CARPETA", actual)
        ]

        if actual.parent != actual:
            opciones.append(("..", actual.parent))

        for directorio in directorios:
            opciones.append((directorio.name, directorio))

        seleccion = max(
            0,
            min(seleccion, len(opciones) - 1)
        )

        limpiar()

        texto("SELECCION CARPETA", 20, 0, YELLOW)

        # Mostrar la ruta en dos lineas
        ruta = str(actual)

        texto(ruta[-38:], 0, 18, BLUE)

        texto("Girar: navegar", 0, 208)
        texto("Pulsar: seleccionar", 0, 224)

        # Ventana de 10 elementos
        inicio = max(0, seleccion - 4)

        for i in range(
            inicio,
            min(inicio + 10, len(opciones))
        ):

            y = 40 + (i - inicio) * 16

            nombre = opciones[i][0][:36]

            if i == seleccion:
                texto("> " + nombre, 0, y, BLUE)
            else:
                texto("  " + nombre, 0, y, WHITE)

        actualizar()

        movimiento, pulsado, cancelar = esperar_evento()

        if cancelar:
            return None

        if movimiento:
            seleccion = (
                seleccion + movimiento
            ) % len(opciones)

        if pulsado:

            nombre, destino = opciones[seleccion]

            if nombre == "ACEPTAR ESTA CARPETA":
                return str(actual)

            actual = destino.resolve()
            seleccion = 0


# ==================================================
# MENU PRINCIPAL
# ==================================================

def menu_principal(pausa_actual, carpeta_actual):

    # Copias temporales: nada se aplica hasta Volver
    pausa = pausa_actual
    carpeta = carpeta_actual

    seleccion = 0

    opciones = [
        "1) Duracion",
        "2) Carpeta",
        "3) Volver"
    ]

    while True:

        limpiar()

        texto("CONFIGURACION", 65, 5, YELLOW)

        for i, opcion in enumerate(opciones):

            y = 50 + i * 32

            if i == seleccion:
                texto("> " + opcion, 20, y, BLUE)
            else:
                texto("  " + opcion, 20, y, WHITE)

        texto(f"Pausa: {pausa} s", 5, 155, YELLOW)

        texto("Carpeta:", 5, 175)
        texto(carpeta[-38:], 5, 191, BLUE)

        texto("Girar: navegar", 5, 207)
        texto("Pulsar: aceptar", 5, 223)

        actualizar()

        movimiento, pulsado, cancelar = esperar_evento()

        # K0 cancela todo el menu
        if cancelar:
            return None

        if movimiento:
            seleccion = (
                seleccion + movimiento
            ) % len(opciones)

        if pulsado:

            if seleccion == 0:

                resultado = menu_duracion(pausa)

                if resultado is None:
                    return None

                pausa = resultado

            elif seleccion == 1:

                resultado = menu_carpeta(carpeta)

                if resultado is None:
                    return None

                carpeta = resultado

            elif seleccion == 2:

                # Confirmar todos los cambios
                return pausa, carpeta


# ==================================================
# SLIDESHOW
# ==================================================

def slideshow(pausa, carpeta):

    imagenes = listar_imagenes(carpeta)

    if not imagenes:

        dibujar_lineas(
            [
                "SIN IMAGENES",
                "",
                str(carpeta)[-38:],
                "",
                "Pulsar encoder: menu"
            ],
            YELLOW
        )

        return

    random.shuffle(imagenes)

    for imagen in imagenes:

        try:
            mostrar_imagen(imagen)

        except Exception as e:
            print(f"Error mostrando {imagen}: {e}")
            continue

        inicio = time.monotonic()

        # Espera no bloqueante para detectar encoder y K0
        while time.monotonic() - inicio < pausa:

            movimiento, pulsado, cancelar = leer_encoder()

            if pulsado:
                return "MENU"

            # K0 en slideshow no modifica la configuracion.
            # Solo se utiliza para cancelar dentro del menu.

            time.sleep(0.005)

    return "CICLO"


# ==================================================
# MAIN
# ==================================================

def main():

    if len(sys.argv) > 1:
        carpeta_inicial = sys.argv[1]
    else:
        carpeta_inicial = str(Path.home())

    carpeta_inicial = str(
        Path(carpeta_inicial).expanduser().resolve()
    )

    if not Path(carpeta_inicial).is_dir():
        print("La carpeta no existe:", carpeta_inicial)
        return

    pausa_confirmada = PAUSA_INICIAL
    carpeta_confirmada = carpeta_inicial

    try:

        while True:

            resultado = slideshow(
                pausa_confirmada,
                carpeta_confirmada
            )

            if resultado == "MENU":

                cambios = menu_principal(
                    pausa_confirmada,
                    carpeta_confirmada
                )

                if cambios is not None:

                    # Aplicar cambios confirmados
                    pausa_confirmada, carpeta_confirmada = cambios

                # Si cambios es None, K0 cancelo todo.
                # Se conservan las variables confirmadas.

    except KeyboardInterrupt:
        print("\nVisor detenido.")

    finally:

        lcd.close()
        spi.close()


if __name__ == "__main__":
    main()
