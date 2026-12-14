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

gfx.fill(BLACK)

gfx.draw_text('Hola, S2 mini', 8, 8, font16)
gfx.rect(5, 40, 200, 30, BLUE)
gfx.fill_rect(8, 44, 80, 20, BLUE)
gfx.line(0, 80, 319, 80, WHITE)
gfx.show()

font16.battery(gfx, 72, 10, 140)
font16.bar_done(gfx, 65, 16, 10, 180)
font16.vumeter(gfx, 70, 8, 300, 90)
gfx.show()

gfx.text_color = color565(255, 0, 0)  # rojo
gfx.text("Hola", 200, 10)
gfx.show(200, 10, 40, 8)

time.sleep(5)

lcd.close()
spi.close()

