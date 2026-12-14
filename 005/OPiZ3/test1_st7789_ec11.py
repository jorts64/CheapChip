"""Orange Pi Zero 3 example using the configured SPI1 CE1 and wPi assignments."""
import time
import wiringpi
import spidev
from st7789_ec11 import ST7789, ST7789Graphics, EC11, color565
import vga2_fonts_8x16 as font16

# Use SPI1 CE1 as the TFT chip-select; verify /dev/spidev1.1 exists.
spi = spidev.SpiDev()
spi.open(1, 1)
spi.mode = 0
spi.max_speed_hz = 20_000_000

wiringpi.wiringPiSetup()
# User's assigned wPi pins. wPi 15 is SPI1 CE1, not a software GPIO.
PIN_DC, PIN_RST = 16, 13
PIN_A, PIN_B, PIN_PUSH, PIN_K0 = 2, 10, 4, 3

lcd = ST7789(spi, cs=None, dc=PIN_DC, rst=PIN_RST,
             width=320, height=240, rotation=1, invert=False, bgr=False,
             gpio=wiringpi)
gfx = ST7789Graphics(lcd, background=color565(0, 0, 0))
knob = EC11(PIN_A, PIN_B, sw=PIN_PUSH, key0=PIN_K0, gpio=wiringpi)

BLACK = color565(0, 0, 0)
WHITE = color565(255, 255, 255)
BLUE = color565(20, 90, 240)
value = 0

def draw_screen():
    gfx.fill(BLACK)
    gfx.draw_text('Orange Pi Zero 3', 8, 8, font16, WHITE)
    gfx.draw_text('ST7789 + encoder EC11', 8, 32, font16, BLUE)
    gfx.rect(59, 79, 202, 26, WHITE)
    gfx.fill_rect(60, 80, 2 * value, 24, BLUE)
    gfx.draw_text('{:3d}%'.format(value), 60, 112, font16, WHITE)
    gfx.draw_text('PUSH: reset', 8, 216, font16, WHITE)
    gfx.show()

draw_screen()
try:
    while True:
        steps, pushed = knob.poll()
        changed = False
        if steps:
            value = max(0, min(100, value + steps))
            changed = True
        if pushed:
            value = 0
            changed = True
        if knob.poll_key0():
            value = 50
            changed = True
        if changed:
            draw_screen()
        time.sleep(0.003)
except KeyboardInterrupt:
    pass
finally:
    lcd.close()
    spi.close()
