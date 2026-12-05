from machine import Pin, PWM
import time
import random

# Configuración para LOLIN S2 Mini
buzzer = PWM(Pin(3))
buzzer.duty(0)
leds = [Pin(p, Pin.OUT) for p in [16, 18, 33, 35, 37, 39]]

# Frecuencias base para octava 4 (C4 a B4)
FREQS_BASE = [262, 277, 294, 311, 330, 349, 370, 392, 415, 440, 466, 494]

# 2. Matriz (lista) de villancicos en formato PICAXE
# Estructura: ("Nombre", velocidad_picaxe, "cadena_hexadecimal")
VILLANCICOS = [
    (
        "Campana sobre campana (Completo)",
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
    ),
    (
        "Los peces en el rio",
        2,
        "$E4,$A9,$E9,$E9,$E8,$E9,$AA,$80,$AB,$80,$A9,$64,$E4,$A9,$E9,$E9,$E8,$E9,$AA,$80,$AB,$80,$A9,$64,$EC,$E9,$A9,$E9,$A9,$80,$A9,$E8,$E6,$A4,$EC,$E4,$A8,$E8,$A8,$AB,$A9,$E8,$E6,$A4,$EC,$E9,$A9,$E9,$A9,$80,$A9,$E8,$E6,$A4,$EC,$E4,$A8,$E8,$A8,$AB,$A9,$E8,$E9,$69"
    ),
    (
        "Les dotze van tocant",
        3,
        "$A5,$A9,$AA,$80,$AA,$A9,$A7,$A9,$65,$A5,$A9,$AA,$80,$AA,$A9,$A7,$A9,$65,$80,$82,$80,$AA,$A9,$A7,$A9,$AA,$A7,$A5,$64,$A5,$A7,$A9,$A7,$A5,$A4,$62"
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
        "O Come, All Ye Faithful (Adeste Fideles)",
        3,
        "$A7,$67,$A2,$A7,$69,$62,$AB,$A9,$AB,$80,$6B,$A9,$A7,$67,$A6,$A4,$A6,$A7,$A9,$AB,$66,$A4,$22,$42,$80,$AB,$40,$6B,$A9,$AB,$A7,$A9,$66,$A4,$A2,$A7,$A7,$A6,$A7,$A9,$67,$A2,$AB,$AB,$A9,$AB,$80,$6B,$A9,$AB,$80,$AB,$A9,$A7,$66,$A7,$80,$6B,$69,$27"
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
        "Campana sobre campana (Fragmento)",
        3,
        "$A7,$A7,$A7,$E7,$E9,$EB,$89,$EB,$C0,$C2,$C0,$EB,$E9,$A7"
    )
]

# 3. Funciones de luces y sonido
def apagar_leds():
    for led in leds:
        led.value(0)

def encender_led_aleatorio():
    apagar_leds()
    for _ in range(random.randint(1, 2)):
        random.choice(leds).value(1)

def tocar_picaxe(speed, cadena_hex):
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
        
        if nota_idx >= 12:  # Silencio
            buzzer.duty(0)
            apagar_leds()
        else:
            freq = FREQS_BASE[nota_idx] * multiplicador_octava.get(oct_bits, 1)
            buzzer.freq(freq)
            buzzer.duty(512)
            encender_led_aleatorio()
            
        time.sleep(duracion)
        buzzer.duty(0)
        time.sleep(0.03)

# 4. Bucle de reproducción aleatoria sin repetir el anterior
ultimo_indice = -1

print("Iniciando caja de música navideña...")
try:
    while True:
        # Elegir un índice distinto al último reproducido
        indice = random.randint(0, len(VILLANCICOS) - 1)
        if len(VILLANCICOS) > 1:
            while indice == ultimo_indice:
                indice = random.randint(0, len(VILLANCICOS) - 1)
        ultimo_indice = indice

        nombre, velocidad, notas = VILLANCICOS[indice]
        print(f"Reproduciendo: {nombre}")
        
        tocar_picaxe(velocidad, notas)
        apagar_leds()
        
        # Pausa entre villancicos
        time.sleep(3)

except KeyboardInterrupt:
    buzzer.deinit()
    apagar_leds()
    print("Reproducción detenida.")
