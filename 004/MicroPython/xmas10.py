import micropython
from machine import Pin, I2S
from neopixel import NeoPixel
import math, struct, time, random

# --- CONFIGURACIÓN ---
PIN_BCLK = 9
PIN_WS = 11
PIN_SD = 7

PIN_LED = 16
NUM_LEDS = 64
LEDS_POR_GRUPO = NUM_LEDS // 3

SAMPLE_RATE = 16000
N = 256  # 16 ms por lectura -> respuesta instantánea

class NeoPixelGRB(NeoPixel):
    def fill(self, color):
        super().fill((color[1], color[0], color[2]))

    def __setitem__(self, index, color):
        super().__setitem__(index, (color[1], color[0], color[2]))

leds = NeoPixelGRB(Pin(PIN_LED, Pin.OUT), NUM_LEDS)

# Búfer I2S pequeño (2048 bytes) para no acumular audio viejo
i2s = I2S(
    0,
    sck=Pin(PIN_BCLK),
    ws=Pin(PIN_WS),
    sd=Pin(PIN_SD),
    mode=I2S.RX,
    bits=32,
    format=I2S.STEREO,
    rate=SAMPLE_RATE,
    ibuf=2048
)
buf = bytearray(N * 8)

VENTANA = tuple(0.5 * (1.0 - math.cos(2.0 * math.pi * i / (N - 1))) for i in range(N))

# 2 frecuencias clave por banda (suficiente resolución y el doble de rápido)
COEFFS_GRAVES = tuple(2.0 * math.cos(2.0 * math.pi * f / SAMPLE_RATE) for f in (75, 130))
COEFFS_AGUDOS = tuple(2.0 * math.cos(2.0 * math.pi * f / SAMPLE_RATE) for f in (3000, 5500))

PALETA_GRAVES = ((0, 0, 255), (110, 0, 255), (255, 0, 140), (255, 20, 0), (255, 90, 0))
PALETA_AGUDOS = ((0, 80, 255), (0, 200, 255), (0, 255, 160), (120, 255, 80), (220, 255, 220))

# Detectar canal izquierdo (0) o derecho (4)
i2s.readinto(buf)
izq = [struct.unpack_from("<i", buf, i)[0] >> 14 for i in range(0, len(buf), 8)]
der = [struct.unpack_from("<i", buf, i + 4)[0] >> 14 for i in range(0, len(buf), 8)]
OFFSET_CANAL = 0 if (max(izq) - min(izq)) >= (max(der) - min(der)) else 4

# Compilado a código nativo Xtensa para máxima velocidad
@micropython.native
def goertzel_nativo(samples, coeff: float) -> float:
    s1 = 0.0
    s2 = 0.0
    for x in samples:
        s0 = x + coeff * s1 - s2
        s2 = s1
        s1 = s0
    power = s1 * s1 + s2 * s2 - coeff * s1 * s2
    return math.sqrt(power) / N if power > 0.0 else 0.0

@micropython.native
def read_audio():
    i2s.readinto(buf)
    raw = [struct.unpack_from("<i", buf, i + OFFSET_CANAL)[0] >> 14 for i in range(0, len(buf), 8)]
    media = sum(raw) / N
    inv_scale = 1.0 / 131072.0
    ventana = VENTANA
    return [((raw[i] - media) * inv_scale) * ventana[i] for i in range(N)]

# Calibración rápida (8 lecturas = ~130 ms)
ruido_b = 0.0
ruido_t = 0.0
for _ in range(8):
    s = read_audio()
    ruido_b += goertzel_nativo(s, COEFFS_GRAVES[0]) + goertzel_nativo(s, COEFFS_GRAVES[1])
    ruido_t += goertzel_nativo(s, COEFFS_AGUDOS[0]) + goertzel_nativo(s, COEFFS_AGUDOS[1])

RUIDO_BASE_BASS = (ruido_b / 8.0) * 1.25
RUIDO_BASE_TREBLE = (ruido_t / 8.0) * 1.25

bass_env = 0.0
treble_env = 0.0
bass_max_din = max(RUIDO_BASE_BASS * 3.0, 0.0005)
treble_max_din = max(RUIDO_BASE_TREBLE * 3.0, 0.0002)

graves_leds = []
agudos_leds = []
ultimo_cambio = 0

def sortear_posiciones():
    global graves_leds, agudos_leds
    pos = list(range(NUM_LEDS))
    for i in range(NUM_LEDS - 1, 0, -1):
        j = random.getrandbits(16) % (i + 1)
        pos[i], pos[j] = pos[j], pos[i]
    graves_leds = pos[:LEDS_POR_GRUPO]
    agudos_leds = pos[LEDS_POR_GRUPO:LEDS_POR_GRUPO * 2]

sortear_posiciones()

def color_paleta(paleta, intensidad):
    if intensidad <= 0.0:
        return paleta[0]
    if intensidad >= 1.0:
        return paleta[-1]
    pos = intensidad * (len(paleta) - 1)
    idx = int(pos)
    frac = pos - idx
    c1, c2 = paleta[idx], paleta[idx + 1]
    return (
        int(c1[0] + (c2[0] - c1[0]) * frac),
        int(c1[1] + (c2[1] - c1[1]) * frac),
        int(c1[2] + (c2[2] - c1[2]) * frac)
    )

# --- BUCLE PRINCIPAL ---
while True:
    samples = read_audio()
    
    bass_raw = goertzel_nativo(samples, COEFFS_GRAVES[0]) + goertzel_nativo(samples, COEFFS_GRAVES[1])
    treble_raw = goertzel_nativo(samples, COEFFS_AGUDOS[0]) + goertzel_nativo(samples, COEFFS_AGUDOS[1])

    bass_limpio = max(0.0, bass_raw - RUIDO_BASE_BASS)
    treble_limpio = max(0.0, treble_raw - RUIDO_BASE_TREBLE)

    bass_max_din = max(bass_limpio, bass_max_din * 0.985, RUIDO_BASE_BASS * 2.5, 0.0003)
    treble_max_din = max(treble_limpio, treble_max_din * 0.985, RUIDO_BASE_TREBLE * 2.5, 0.0001)

    bass_norm = min(1.0, bass_limpio / bass_max_din)
    treble_norm = min(1.0, treble_limpio / treble_max_din)

    # Caída más rápida (0.45 / 0.55) para que siga golpes rápidos sin arrastrar
    bass_env = bass_norm if bass_norm > bass_env else bass_env * 0.45 + bass_norm * 0.55
    treble_env = treble_norm if treble_norm > treble_env else treble_env * 0.40 + treble_norm * 0.60

    ahora = time.ticks_ms()
    if (bass_norm > 0.75 or treble_norm > 0.75) and time.ticks_diff(ahora, ultimo_cambio) > 140:
        sortear_posiciones()
        ultimo_cambio = ahora

    brillo_b = (bass_env ** 1.4) * 0.6
    brillo_t = (treble_env ** 1.4) * 0.6

    col_b = color_paleta(PALETA_GRAVES, bass_env)
    col_t = color_paleta(PALETA_AGUDOS, treble_env)

    c_bass = (int(col_b[0] * brillo_b), int(col_b[1] * brillo_b), int(col_b[2] * brillo_b))
    c_treble = (int(col_t[0] * brillo_t), int(col_t[1] * brillo_t), int(col_t[2] * brillo_t))

    leds.fill((0, 0, 0))
    for i in graves_leds:
        leds[i] = c_bass
    for i in agudos_leds:
        leds[i] = c_treble
    leds.write()

