from machine import Pin, PWM
import time
import random

# 1. Configuración de pines
buzzer = PWM(Pin(3))
buzzer.duty(0)  # Empezar en silencio

# Lista de pines para los LEDs
led_pins = [16, 18, 33, 35, 37, 39]
leds = [Pin(pin, Pin.OUT) for pin in led_pins]

# 2. Diccionario de frecuencias de notas musicales (en Hz)
NOTAS = {
    'C4': 262, 'D4': 294, 'E4': 330, 'F4': 349, 'G4': 392, 'A4': 440, 'B4': 494,
    'C5': 523, 'D5': 587, 'E5': 659, 'F5': 698, 'G5': 784, 'A5': 880, 'B5': 988,
    'PAUSA': 0
}

# 3. Melodía: Jingle Bells (Navidad, Navidad)
# Formato: ('NOTA', duracion_en_segundos)
jingle_bells = [
    ('E4', 0.25), ('E4', 0.25), ('E4', 0.5),
    ('E4', 0.25), ('E4', 0.25), ('E4', 0.5),
    ('E4', 0.25), ('G4', 0.25), ('C4', 0.35), ('D4', 0.15), ('E4', 0.8),
    ('PAUSA', 0.2),
    ('F4', 0.25), ('F4', 0.25), ('F4', 0.35), ('F4', 0.15),
    ('F4', 0.25), ('E4', 0.25), ('E4', 0.25), ('E4', 0.15), ('E4', 0.15),
    ('E4', 0.25), ('D4', 0.25), ('D4', 0.25), ('E4', 0.25), ('D4', 0.5), ('G4', 0.5),
    ('PAUSA', 0.3)
]

# 4. Funciones de control
def apagar_leds():
    for led in leds:
        led.value(0)

def encender_led_aleatorio():
    apagar_leds()
    # Selecciona 1 o 2 veces un LED al azar usando random.choice
    cantidad = random.randint(1, 2)
    for _ in range(cantidad):
        led = random.choice(leds)
        led.value(1)

def tocar_melodia(melodia):
    for nota, duracion in melodia:
        frecuencia = NOTAS[nota]
        
        if frecuencia == 0:
            buzzer.duty(0)
            apagar_leds()
        else:
            buzzer.freq(frecuencia)
            buzzer.duty(512)  # Volumen medio (rango 0-1023)
            encender_led_aleatorio()
            
        time.sleep(duracion)
        
        # Breve pausa entre notas para que se distingan bien
        buzzer.duty(0)
        time.sleep(0.05)

# 5. Bucle principal
print("Iniciando villancico...")
try:
    while True:
        tocar_melodia(jingle_bells)
        apagar_leds()
        time.sleep(2)  # Pausa de 2 segundos antes de repetir
except KeyboardInterrupt:
    buzzer.deinit()
    apagar_leds()
    print("Programa detenido.")
