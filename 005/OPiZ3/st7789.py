"""Small ST7789 driver for Linux SBCs using spidev + wiringpi (wPi numbering)."""
from __future__ import annotations
import time

_SWRESET, _SLPOUT, _NORON, _INVON, _DISPON = 0x01, 0x11, 0x13, 0x21, 0x29
_CASET, _RASET, _RAMWR, _MADCTL, _COLMOD = 0x2A, 0x2B, 0x2C, 0x36, 0x3A

class ST7789:
    def __init__(self, spi, gpio, dc, rst=None, width=240, height=320,
                 x_offset=0, y_offset=0, rotation=0, invert=True, bgr=True):
        self.spi, self.gpio, self.dc, self.rst = spi, gpio, dc, rst
        self.width, self.height = width, height
        self.x_offset, self.y_offset = x_offset, y_offset
        self.rotation, self.invert, self.bgr = rotation % 4, invert, bgr
        gpio.pinMode(dc, gpio.OUTPUT)
        if rst is not None:
            gpio.pinMode(rst, gpio.OUTPUT)
            self._write_pin(rst, 1); time.sleep(.01); self._write_pin(rst, 0)
            time.sleep(.05); self._write_pin(rst, 1); time.sleep(.12)
        self._command(_SWRESET); time.sleep(.15)
        self._command(_SLPOUT); time.sleep(.12)
        self._command(_COLMOD, b'\x55')
        self._command(_MADCTL, bytes([self._madctl()]))
        if invert: self._command(_INVON)
        self._command(_NORON); time.sleep(.01)
        self._command(_DISPON); time.sleep(.12)

    def _write_pin(self, pin, value):
        self.gpio.digitalWrite(pin, value)
    def _madctl(self):
        # MX/MY/MV, plus RGB/BGR color order. Tune rotation/offset for the panel.
        values = (0x00, 0x60, 0xC0, 0xA0)
        return values[self.rotation] | (0x08 if self.bgr else 0)
    def _command(self, command, data=b''):
        self._write_pin(self.dc, 0); self.spi.writebytes([command])
        if data:
            self._write_pin(self.dc, 1); self.spi.writebytes(list(data))
    def _window(self, x0, y0, x1, y1):
        x0 += self.x_offset; x1 += self.x_offset
        y0 += self.y_offset; y1 += self.y_offset
        self._command(_CASET, bytes((x0 >> 8, x0 & 255, x1 >> 8, x1 & 255)))
        self._command(_RASET, bytes((y0 >> 8, y0 & 255, y1 >> 8, y1 & 255)))
        self._write_pin(self.dc, 0); self.spi.writebytes([_RAMWR])
        self._write_pin(self.dc, 1)
    @staticmethod
    def color565(r, g, b): return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    def fill(self, color): self.fill_rect(0, 0, self.width, self.height, color)
    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0,x), max(0,y); x1, y1 = min(self.width,x+w), min(self.height,y+h)
        if x0 >= x1 or y0 >= y1: return
        px = bytes((color >> 8, color & 255)) * (x1-x0)
        self._window(x0,y0,x1-1,y1-1)
        # Chunk rows to avoid oversized Python lists / SPI transfers.
        for _ in range(y1-y0): self.spi.writebytes2(px)
    def pixel(self, x, y, color): self.fill_rect(x,y,1,1,color)
    def hline(self, x, y, w, color): self.fill_rect(x,y,w,1,color)
    def vline(self, x, y, h, color): self.fill_rect(x,y,1,h,color)
    def rect(self,x,y,w,h,color):
        self.hline(x,y,w,color); self.hline(x,y+h-1,w,color)
        self.vline(x,y,h,color); self.vline(x+w-1,y,h,color)
    def line(self,x0,y0,x1,y1,color):
        dx, sx = abs(x1-x0), 1 if x0<x1 else -1
        dy, sy = -abs(y1-y0), 1 if y0<y1 else -1
        err = dx+dy
        while True:
            self.pixel(x0,y0,color)
            if x0==x1 and y0==y1: break
            e2=2*err
            if e2>=dy: err+=dy; x0+=sx
            if e2<=dx: err+=dx; y0+=sy
    def text(self, x, y, value, color=0xFFFF, background=None, scale=1):
        """Draw text via Pillow (optional dependency); RGB565 colors."""
        from PIL import Image, ImageDraw, ImageFont
        font=ImageFont.load_default(); box=font.getbbox(str(value))
        im=Image.new('RGB',(box[2]-box[0],box[3]-box[1]), self._rgb(background or 0))
        ImageDraw.Draw(im).text((-box[0],-box[1]),str(value),font=font,fill=self._rgb(color))
        if scale != 1: im=im.resize((im.width*scale,im.height*scale))
        raw=bytearray()
        for r,g,b in im.getdata():
            c=self.color565(r,g,b); raw.extend((c>>8,c&255))
        self._window(x,y,x+im.width-1,y+im.height-1)
        self.spi.writebytes2(raw)
    @staticmethod
    def _rgb(c): return (((c>>11)&31)*255//31, ((c>>5)&63)*255//63, (c&31)*255//31)
    def close(self):
        self._command(0x28); self._command(0x10)
