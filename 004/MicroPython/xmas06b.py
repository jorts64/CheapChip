from machine import Pin, I2S
import neopixel
import math
import struct
import time
import random
import micropython


# 1. Configuración I2S para MAX98357 en LOLIN S2 Mini
SAMPLE_RATE = 22050
audio_out = I2S(
    0,
    sck=Pin(9),      # BCLK
    ws=Pin(11),       # LRC
    sd=Pin(7),       # DIN
    mode=I2S.TX,
    bits=16,
    format=I2S.MONO,
    rate=SAMPLE_RATE,
    ibuf=4096
)

# ============================================================
# CONFIGURACIÓN DE LA TIRA NEOPIXEL
# ============================================================

PIN_NEOPIXEL = 16       # GPIO conectado al DIN de la tira
NUM_NEOPIXELS = 64    # Número total de LEDs de la tira

class NeoPixelGRB(neopixel.NeoPixel):
    def fill(self, color):
        grb = (color[1], color[0], color[2])
        super().fill(grb)

    def __setitem__(self, index, color):
        grb = (color[1], color[0], color[2])
        super().__setitem__(index, grb)

neopixel_leds = NeoPixelGRB(
    Pin(PIN_NEOPIXEL, Pin.OUT),
    NUM_NEOPIXELS
)

# ============================================================
# CONFIGURACIÓN DE LA TIRA NEOPIXEL2
# ============================================================

PIN_NEOPIXEL2 = 12       # GPIO conectado al DIN de la tira
NUM_NEOPIXELS2 = 7    # Número total de LEDs de la tira

neopixel_leds2 = neopixel.NeoPixel(
    Pin(PIN_NEOPIXEL2, Pin.OUT),
    NUM_NEOPIXELS2
)


# ============================================================
# COLORES FIJOS PARA LAS 12 NOTAS CROMÁTICAS
# Índices: 0=DO, 1=DO#, 2=RE ... 11=SI
# ============================================================

COLORES_NOTAS = (
    (255,   0,   0),   # 0  DO
    (255,  40,   0),   # 1  DO#
    (255, 100,   0),   # 2  RE
    (255, 180,   0),   # 3  RE#
    (255, 255,   0),   # 4  MI
    (  0, 255,   0),   # 5  FA
    (  0, 255, 100),   # 6  FA#
    (  0, 255, 255),   # 7  SOL
    (  0, 100, 255),   # 8  SOL#
    (  0,   0, 255),   # 9  LA
    (100,   0, 255),   # 10 LA#
    (255,   0, 255)    # 11 SI
)
# Frecuencias base para octava 4 (C4 a B4)
FREQS_BASE = [262, 277, 294, 311, 330, 349, 370, 392, 415, 440, 466, 494]

# 3. Colección completa de 12 villancicos en formato PICAXE
VILLANCICOS = [
    (
        "White Christmas",
        4,
        "$6B,$80,$EB,$A9,$AB,$67,$A9,$AB,$80,$42,$EC,$80,$82,$84,$82,$80,$EB,$A9,$67,$EC,$A7,$A9,$AB,$AB,$AB,$82,$A9,$67,$EC,$A7,$A9,$AB,$AB,$AB,$82,$80,$69,$EC,$6B,$80,$EB,$A9,$AB,$67,$A9,$AB,$80,$42,$EC,$80,$82,$84,$82,$80,$EB,$A9,$67,$EC,$A7,$A9,$6B,$82,$80,$EB,$A9,$67"
    ),
    (
        "Amazing Grace",
        4,
        "$A2,$67,$EB,$E7,$6B,$A9,$67,$A4,$62,$A2,$67,$EB,$E7,$6B,$A9,$22,$EB,$62,$EB,$E7,$6B,$A9,$67,$A4,$62,$A2,$67,$EB,$E7,$6B,$A9,$27"
    ),
    (
        "O Christmas Tree (O Tannenbaum)",
        3,
        "$A2,$E7,$E7,$67,$A9,$EB,$EB,$6B,$EB,$A9,$EB,$80,$A6,$A9,$67,$A2,$E7,$E7,$67,$A9,$EB,$EB,$6B,$EB,$A9,$EB,$80,$A6,$A9,$67,$82,$E2,$EB,$44,$80,$E0,$A9,$42,$80,$EB,$A9,$67,$A2,$E7,$E7,$67,$A9,$EB,$EB,$6B,$EB,$A9,$EB,$80,$A6,$A9,$67"
    ),
    (
        "Ande, ande, ande, la Marimorena",
        2,
        "$E7,$E9,$EB,$EB,$EB,$E9,$EB,$80,$A9,$EC,$E9,$EB,$80,$80,$80,$EB,$82,$80,$EB,$A9,$EC,$E7,$E9,$EB,$EB,$EB,$E9,$EB,$80,$A9,$EC,$E9,$EB,$80,$80,$EB,$A9,$A7,$EC,$82,$82,$82,$E4,$82,$80,$EB,$A9,$EC,$80,$80,$80,$E2,$80,$EB,$A9,$A7,$EC,$82,$82,$82,$E4,$82,$80,$EB,$A9,$EC,$80,$80,$E0,$EB,$A9,$67"
    ),
    (
        "Rudolph the Red-Nosed Reindeer",
        2,
        "$E7,$A9,$E7,$A4,$80,$A9,$67,$E7,$E9,$E7,$E9,$E7,$80,$66,$E6,$A7,$E6,$A2,$AB,$A9,$67,$E7,$E9,$E7,$E9,$E7,$82,$69,$EC,$E7,$A9,$E7,$A4,$80,$A9,$67,$E7,$E9,$E7,$E9,$E7,$80,$66,$E6,$A7,$E6,$A2,$AB,$A9,$67,$E7,$E9,$E7,$E9,$E7,$84,$60"
    ),
    (
        "All I Want for Christmas Is You",
        2,
        "$A7,$AB,$82,$86,$84,$82,$AB,$A9,$EC,$84,$82,$80,$82,$80,$AB,$A9,$A7,$EC,$A8,$80,$83,$82,$80,$A8,$A6,$A3,$EC,$82,$80,$AB,$A9,$A7,$A9,$A7,$64"
    ),
    (
        "Caga Tió",
        2,
        "$A7,$A7,$A9,$A7,$64,$A7,$A7,$A9,$A7,$64,$EB,$EB,$80,$EB,$A9,$A7,$EC,$EB,$EB,$80,$EB,$A9,$A7,$EC,$82,$80,$EB,$A9,$67,$82,$80,$EB,$A9,$67"
    ),
    (
        "A Betlem me'n vull anar",
        2,
        "$E2,$A7,$E7,$A9,$E9,$EB,$EB,$80,$A9,$EC,$80,$A9,$E7,$A9,$EB,$A9,$67,$E2,$A7,$E7,$A9,$E9,$EB,$EB,$80,$A9,$EC,$80,$A9,$E7,$A9,$EB,$A9,$67,$EC,$82,$80,$EB,$A9,$A7,$E9,$EB,$A9,$67,$EC,$82,$80,$EB,$A9,$A7,$E9,$EB,$A9,$67"
    ),
    (
        "El noi de la mare",
        4,
        "$A2,$67,$E9,$EB,$69,$A7,$E9,$EB,$80,$6B,$A9,$A7,$69,$A2,$67,$E9,$EB,$69,$A7,$E9,$EB,$80,$6B,$A9,$A7,$67,$EC,$80,$82,$84,$62,$80,$EB,$80,$82,$60,$A9,$EB,$80,$6B,$A9,$A7,$69,$A2,$67,$E9,$EB,$69,$A7,$E9,$EB,$80,$6B,$A9,$A7,$67"
    ),
    (
        "Jingle Bells",
        2,
        "$EB,$EB,$EB,$EC,$EB,$EB,$EB,$EC,$EB,$C2,$E7,$E9,$AB,$C0,$C0,$80,$EB,$EB,$AB,$EB,$E9,$E9,$EB,$A9,$C2"
    ),
    (
        "Noche de Paz (Silent Night)",
        4,
        "$A7,$E9,$E7,$64,$A7,$E9,$E7,$64,$82,$E2,$6B,$80,$E0,$67,$A9,$E9,$AB,$E9,$E7,$A7,$E9,$E7,$64"
    ),
    (
        "We Wish You a Merry Christmas",
        3,
        "$E2,$A7,$E7,$E9,$E7,$E6,$A4,$A4,$A4,$A9,$E9,$EB,$E9,$E7,$A6,$A2,$A2,$AB,$EB,$C0,$EB,$E9,$A7,$A4,$E2,$E2,$A4,$A9,$A6,$67"
    ),
    (
        "O Come, All Ye Faithful (Adeste Fideles)",
        3,
        "$A7,$67,$A2,$A7,$69,$62,$AB,$A9,$AB,$80,$6B,$A9,$A7,$67,$A6,$A4,$A6,$A7,$A9,$AB,$66,$A4,$22,$42,$80,$AB,$40,$6B,$A9,$AB,$A7,$A9,$66,$A4,$A2,$A7,$A7,$A6,$A7,$A9,$67,$A2,$AB,$AB,$A9,$AB,$80,$6B,$A9,$AB,$80,$AB,$A9,$A7,$66,$A7,$80,$6B,$69,$27"
    ),
    (
        "El cant dels ocells",
        4,
        "$A2,$69,$6A,$80,$6A,$A9,$6A,$A7,$A9,$65,$64,$22,$A2,$69,$6A,$80,$6A,$A9,$6A,$A7,$A9,$65,$64,$22,$A9,$42,$80,$AB,$80,$A9,$A7,$69,$A7,$65,$64,$A2,$69,$6A,$69,$A7,$65,$64,$22"
    ),
    (
        "Fum, fum, fum",
        2,
        "$E9,$68,$E9,$A9,$E4,$A9,$EC,$E9,$68,$E9,$A9,$E4,$A9,$EC,$80,$EB,$A9,$A8,$A9,$A4,$64,$80,$EB,$A9,$A8,$A9,$A4,$64,$EC,$E9,$68,$E9,$A9,$E4,$A9"
    ),
    (
        "El desembre congelat",
        3,
        "$A0,$A5,$E5,$E7,$A9,$E9,$EA,$80,$EA,$80,$A9,$65,$A9,$A7,$E7,$E9,$AA,$E9,$E7,$A5,$65,$80,$A9,$67,$A5,$80,$A9,$67,$A5,$80,$EA,$A9,$A7,$A5,$65"
    ),
    (
        "Les dotze van tocant",
        3,
        "$A5,$A9,$AA,$80,$AA,$A9,$A7,$A9,$65,$A5,$A9,$AA,$80,$AA,$A9,$A7,$A9,$65,$80,$82,$80,$AA,$A9,$A7,$A9,$AA,$A7,$A5,$64,$A5,$A7,$A9,$A7,$A5,$A4,$62"
    ),
    (
        "Los peces en el rio",
        2,
        "$E4,$A9,$E9,$E9,$E8,$E9,$AA,$80,$AB,$80,$A9,$64,$E4,$A9,$E9,$E9,$E8,$E9,$AA,$80,$AB,$80,$A9,$64,$EC,$E9,$A9,$E9,$A9,$80,$A9,$E8,$E6,$A4,$EC,$E4,$A8,$E8,$A8,$AB,$A9,$E8,$E6,$A4,$EC,$E9,$A9,$E9,$A9,$80,$A9,$E8,$E6,$A4,$EC,$E4,$A8,$E8,$A8,$AB,$A9,$E8,$E9,$69"
    ),
    (
        "Campana sobre campana",
        3,
        "$A7,$A7,$A7,$E7,$E9,$EB,$89,$EB,$80,$82,$80,$EB,$E9,$67,$A7,$A7,$A7,$E7,$E9,$EB,$89,$EB,$80,$82,$80,$EB,$E9,$67,$EC,$EB,$82,$82,$80,$EB,$82,$82,$80,$82,$84,$82,$80,$6B,$EC,$80,$84,$84,$82,$80,$EB,$80,$EB,$A9,$67"
    ),
    (
        "El tamborilero",
        3,
        "$A2,$67,$69,$EB,$EB,$EB,$EB,$EC,$EB,$80,$EB,$67,$EC,$A2,$67,$69,$EB,$EB,$EB,$EB,$EC,$EB,$80,$EB,$67,$EC,$69,$6B,$80,$82,$82,$82,$84,$82,$80,$6B,$69,$EC,$69,$6B,$80,$82,$82,$82,$84,$86,$84,$82,$80,$6B,$EC,$69,$80,$6B,$69,$67,$EC,$A9,$A7,$A9,$A7,$66,$EC,$A9,$A7,$A9,$A7,$66,$67"
    ),
    (
        "Arre borriquito",
        2,
        "$A7,$A7,$EB,$A7,$E4,$A2,$A7,$A7,$EB,$A7,$E4,$A2,$EC,$A9,$A9,$80,$A9,$E6,$A4,$A9,$A9,$80,$A9,$E6,$A4,$EC,$82,$80,$EB,$A9,$A7,$E9,$A7,$E6,$A4,$A2,$82,$80,$EB,$A9,$A7,$E9,$A7,$E6,$A4,$67"
    )
]

# ============================================================
# FUNCIONES DE ILUMINACIÓN
# ============================================================

def apagar_leds():
    """
    Apaga todos los NeoPixel.
    """

    # Apagar toda la tira NeoPixel
    neopixel_leds.fill((0, 0, 0))
    neopixel_leds.write()

    # Apagar toda la tira NeoPixel2
    neopixel_leds2.fill((0, 0, 0))
    neopixel_leds2.write()

def encender_led_aleatorio(nota_idx):
    """
    Enciende aleatoriamente un tercio de los NeoPixel
    con el color fijo de la nota musical.
    """

    # Apagar todos los LEDs
    apagar_leds()

    # Índice de nota válido: 0 a 11
    nota_idx = nota_idx % 12

    # Color de la nota
    color = COLORES_NOTAS[nota_idx]

    # Número de LEDs que se encenderán
    cantidad_leds = max(1, NUM_NEOPIXELS // 3)

    # Selección aleatoria de posiciones sin repetir
    seleccionados = []

    while len(seleccionados) < cantidad_leds:

        indice = random.getrandbits(16) % NUM_NEOPIXELS

        if indice not in seleccionados:
            seleccionados.append(indice)

    # Encender los NeoPixel seleccionados
    for indice in seleccionados:
        neopixel_leds[indice] = color

    # Actualizar la tira
    neopixel_leds.write()
    
    """
    Enciende todos los NeoPixel de la tira 2
    con el color fijo de la nota musical.
    """
    neopixel_leds2.fill(color)
    neopixel_leds2.write()

# 5. Generador de audio I2S sin cortes (búfer único por nota)TABLA_SENO = bytearray(256 * 2)
VOLUMEN = 26000  # Rango seguro: entre 15000 y 30000 (máximo absoluto: 32767)

TABLA_SENO = bytearray(256 * 2)
for i in range(256):
    val = int(VOLUMEN * math.sin(2.0 * math.pi * i / 256))
    TABLA_SENO[i * 2] = val & 0xFF
    TABLA_SENO[i * 2 + 1] = (val >> 8) & 0xFF

# Único búfer reutilizable (soporta notas de hasta 2.5 segundos sin crear memoria nueva)
MAX_MUESTRAS = int(SAMPLE_RATE * 2.5)
BUF_GLOBAL = bytearray(MAX_MUESTRAS * 2)
MV_GLOBAL = memoryview(BUF_GLOBAL)

SILENCIO_20MS = bytearray(int(SAMPLE_RATE * 0.02) * 2)

@micropython.viper
def _llenar_buffer(buf_ptr: ptr8, tabla_ptr: ptr8, num_muestras: int, paso_fp: int):
    fase: int = 0
    fade: int = 440  # ~20 ms de rampa suave
    for i in range(num_muestras):
        idx: int = ((fase >> 16) & 255) << 1
        # Reconstrucción explícita con signo de 16 bits
        lo: int = tabla_ptr[idx]
        hi: int = tabla_ptr[idx + 1]
        muestra: int = lo | (hi << 8)
        if muestra >= 32768:
            muestra -= 65536

        if i < fade:
            muestra = (muestra * i) // fade
        elif i >= num_muestras - fade:
            muestra = (muestra * (num_muestras - 1 - i)) // fade

        out_idx: int = i << 1
        buf_ptr[out_idx] = muestra & 0xFF
        buf_ptr[out_idx + 1] = (muestra >> 8) & 0xFF
        fase += paso_fp

def enviar_silencio(duracion_seg):
    bloques = int(duracion_seg / 0.02)
    for _ in range(bloques):
        audio_out.write(SILENCIO_20MS)

def tocar_nota_i2s(freq, duracion_seg):
    if freq <= 0:
        enviar_silencio(duracion_seg)
        return

    num_muestras = int(SAMPLE_RATE * duracion_seg)
    if num_muestras > MAX_MUESTRAS:
        num_muestras = MAX_MUESTRAS
    if num_muestras % 2 != 0:
        num_muestras += 1

    paso_fp = int((freq * 256.0 / SAMPLE_RATE) * 65536)
    _llenar_buffer(BUF_GLOBAL, TABLA_SENO, num_muestras, paso_fp)
    
    # Enviamos solo la porción usada usando memoryview (cero asignación de RAM)
    audio_out.write(MV_GLOBAL[:num_muestras * 2])
    audio_out.write(SILENCIO_20MS)
    
def tocar_picaxe_i2s(speed, cadena_hex):
    items = cadena_hex.replace('$', '').replace(' ', '').split(',')
    tiempo_corchea = speed * 0.085
    multiplicador_duracion = {0: 8, 1: 4, 2: 2, 3: 1}
    multiplicador_octava = {2: 1, 0: 2, 1: 4}

    for item in items:
        if not item:
            continue
        val = int(item, 16)
        
        dur_bits = (val >> 6) & 0x03
        oct_bits = (val >> 4) & 0x03
        nota_idx = val & 0x0F
        duracion = tiempo_corchea * multiplicador_duracion[dur_bits]
        
        if nota_idx >= 12:
            apagar_leds()
            enviar_silencio(duracion)
        else:
            freq = FREQS_BASE[nota_idx] * multiplicador_octava.get(oct_bits, 1)
            encender_led_aleatorio(nota_idx)
            tocar_nota_i2s(freq, duracion)
            apagar_leds()

# 6. Bucle principal aleatorio
ultimo_indice = -1
print("Iniciando caja de música navideña I2S...")

try:
    while True:
        indice = random.randint(0, len(VILLANCICOS) - 1)
        if len(VILLANCICOS) > 1:
            while indice == ultimo_indice:
                indice = random.randint(0, len(VILLANCICOS) - 1)
        ultimo_indice = indice

        nombre, velocidad, notas = VILLANCICOS[indice]
        print(f"Reproduciendo: {nombre}")
        
        tocar_picaxe_i2s(velocidad, notas)
        apagar_leds()
        time.sleep(1)

except KeyboardInterrupt:
    audio_out.deinit()
    apagar_leds()
    print("Reproducción detenida.")

            

