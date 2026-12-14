"""Linux Orange Pi port of the MicroPython ST7789 + EC11 API.

Uses spidev for SPI, wiringpi (wiringOP-Python) with wPi numbering for GPIO,
and Pillow for PNG decoding. Graphics API follows the original module.
"""
import time
from array import array


def color565(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


class ST7789:
    WIDTH, HEIGHT = 320, 240

    def __init__(self, spi, cs=None, dc=2, rst=None, width=320, height=240,
                 rotation=1, x_offset=0, y_offset=0, invert=False, bgr=False,
                 backlight=None, gpio=None):
        """`spi` is an opened spidev.SpiDev; GPIO arguments are wPi pin numbers.

        When `cs` is None the SPI controller's chip-select is used. A software
        CS pin can be supplied as a wPi pin number for modules wired that way.
        """
        if gpio is None:
            import wiringpi as gpio
        self.gpio, self.spi = gpio, spi
        self.cs, self.dc, self.rst, self.backlight = cs, dc, rst, backlight
        self.x_offset, self.y_offset = x_offset, y_offset
        self.bgr = bool(bgr)
        self._buf = bytearray(256)
        self._pixel_buf = bytearray(2)
        for pin in (cs, dc, rst, backlight):
            if pin is not None:
                gpio.pinMode(pin, gpio.OUTPUT)
        self._pin(dc, 1)
        self._pin(cs, 1)
        self._pin(rst, 1)
        self._pin(backlight, 1)
        if rst is not None:
            self._pin(rst, 0); time.sleep(.05)
            self._pin(rst, 1); time.sleep(.12)
        self._command(0x01); time.sleep(.15)
        self._command(0x11); time.sleep(.12)
        self._command(0x3A, b'\x55')
        self._command(0x36, b'\x00')
        self._command(0x21 if invert else 0x20)
        self._command(0x13)
        self._command(0x29); time.sleep(.02)
        self.rotation(rotation)
        self.fill(0)

    def _pin(self, pin, value):
        if pin is not None:
            self.gpio.digitalWrite(pin, value)
    def _select(self, active): self._pin(self.cs, 0 if active else 1)
    def _command(self, command, data=None):
        self._select(True); self._pin(self.dc, 0)
        self.spi.writebytes([command])
        if data:
            self._pin(self.dc, 1); self.spi.writebytes2(data)
        self._select(False)

    def rotation(self, value):
        value &= 3
        madctl = (0x00, 0x60, 0xC0, 0xA0)[value] | (0x08 if self.bgr else 0)
        self._command(0x36, bytes((madctl,)))
        self.rotation_value = value
        self.width, self.height = ((320, 240) if value & 1 else (240, 320))

    def _window(self, x, y, w, h):
        x0, y0 = x + self.x_offset, y + self.y_offset
        x1, y1 = x0 + w - 1, y0 + h - 1
        self._command(0x2A, bytes((x0 >> 8, x0 & 255, x1 >> 8, x1 & 255)))
        self._command(0x2B, bytes((y0 >> 8, y0 & 255, y1 >> 8, y1 & 255)))
        self._select(True); self._pin(self.dc, 0); self.spi.writebytes([0x2C]); self._pin(self.dc, 1)

    def fill(self, color): self.fill_rect(0, 0, self.width, self.height, color)
    def fill_rect(self, x, y, w, h, color):
        x0,y0=max(0,x),max(0,y); x1,y1=min(self.width,x+w),min(self.height,y+h)
        if x1 <= x0 or y1 <= y0: return
        self._window(x0,y0,x1-x0,y1-y0)
        hi,lo=(color>>8)&255,color&255
        for i in range(0,len(self._buf),2): self._buf[i],self._buf[i+1]=hi,lo
        remaining=(x1-x0)*(y1-y0)*2
        while remaining:
            count=min(remaining,len(self._buf)); self.spi.writebytes2(memoryview(self._buf)[:count]); remaining-=count
        self._select(False)
    def pixel(self,x,y,color):
        if 0<=x<self.width and 0<=y<self.height:
            self._window(x,y,1,1); self.spi.writebytes2(bytes((color>>8,color&255))); self._select(False)
    def hline(self,x,y,w,color): self.fill_rect(x,y,w,1,color)
    def vline(self,x,y,h,color): self.fill_rect(x,y,1,h,color)
    def close(self): self._command(0x28); self._command(0x10)


class _FrameBuffer:
    """Small RGB565 framebuffer implementing the MicroPython framebuf methods."""
    def __init__(self, w, h, buf): self.width,self.height,self.buffer=w,h,buf
    def _index(self,x,y): return (y*self.width+x)*2
    def pixel(self,x,y,color=None):
        if not (0<=x<self.width and 0<=y<self.height): return None
        i=self._index(x,y)
        if color is None: return self.buffer[i] | self.buffer[i+1]<<8
        self.buffer[i],self.buffer[i+1]=color&255,(color>>8)&255
    def fill(self,c): self.fill_rect(0,0,self.width,self.height,c)
    def fill_rect(self,x,y,w,h,c):
        x0,y0=max(0,x),max(0,y); x1,y1=min(self.width,x+w),min(self.height,y+h)
        if x0>=x1 or y0>=y1:return
        row=bytes((c&255,(c>>8)&255))*(x1-x0)
        for yy in range(y0,y1):
            i=self._index(x0,yy); self.buffer[i:i+len(row)]=row
    def hline(self,x,y,w,c): self.fill_rect(x,y,w,1,c)
    def vline(self,x,y,h,c): self.fill_rect(x,y,1,h,c)
    def line(self,x0,y0,x1,y1,c):
        dx,sx=abs(x1-x0),1 if x0<x1 else -1; dy,sy=-abs(y1-y0),1 if y0<y1 else -1; err=dx+dy
        while True:
            self.pixel(x0,y0,c)
            if x0==x1 and y0==y1: break
            e=2*err
            if e>=dy:err+=dy;x0+=sx
            if e<=dx:err+=dx;y0+=sy
    def rect(self,x,y,w,h,c,fill=False):
        if fill:self.fill_rect(x,y,w,h,c);return
        self.hline(x,y,w,c);self.hline(x,y+h-1,w,c);self.vline(x,y,h,c);self.vline(x+w-1,y,h,c)
    def ellipse(self,x,y,xr,yr,c,fill=False,mask=15):
        if xr<0 or yr<0:return
        # Midpoint-like scan; supports the same centre/radius convention as framebuf.
        for yy in range(-yr,yr+1):
            xx=int(xr*((max(0,yr*yr-yy*yy)/(yr*yr or 1))**.5)) if yr else xr
            self.hline(x-xx,y+yy,2*xx+1,c) if fill else (self.pixel(x-xx,y+yy,c),self.pixel(x+xx,y+yy,c))
    def poly(self,x,y,coords,c,fill=False):
        pts=[(x+coords[i],y+coords[i+1]) for i in range(0,len(coords),2)]
        if len(pts)<2:return
        for p,q in zip(pts,pts[1:]+pts[:1]):self.line(*p,*q,c)
        if fill:
            ymin=max(0,min(p[1] for p in pts)); ymax=min(self.height-1,max(p[1] for p in pts))
            for yy in range(ymin,ymax+1):
                xs=[]
                for (x1,y1),(x2,y2) in zip(pts,pts[1:]+pts[:1]):
                    if (y1<=yy<y2) or (y2<=yy<y1): xs.append(int(x1+(yy-y1)*(x2-x1)/(y2-y1)))
                if len(xs)>1:self.hline(min(xs),yy,max(xs)-min(xs)+1,c)
    def scroll(self,dx,dy):
        old=bytearray(self.buffer)
        for y in range(self.height):
            for x in range(self.width):
                sx,sy=x-dx,y-dy
                if 0<=sx<self.width and 0<=sy<self.height:
                    a=self._index(x,y); b=self._index(sx,sy); self.buffer[a:a+2]=old[b:b+2]
                else:self.pixel(x,y,0)
    def blit(self,source,x,y,key=-1,palette=None):
        for sy in range(source.height):
            for sx in range(source.width):
                c=source.pixel(sx,sy)
                if c!=key:self.pixel(x+sx,y+sy,c if palette is None else palette.pixel(c,0))
    def text(self,s,x,y,c):
        import vga2_fonts_8x8 as font
        _draw_bitmap(self,s,x,y,font,c,None)


def _draw_bitmap(fb,text,x,y,font,fg,bg):
    cx,cy=x,y
    for ch in text:
        if ch=='\n':cx,cy=x,cy+font.HEIGHT;continue
        code=ord(ch)
        if bg is not None:fb.fill_rect(cx,cy,font.WIDTH,font.HEIGHT,bg)
        if font.FIRST<=code<=font.LAST:
            index=(code-font.FIRST)*font.HEIGHT
            for row in range(font.HEIGHT):
                bits=font._FONT[index+row]
                for col in range(font.WIDTH):
                    if bits & (0x80>>col):fb.pixel(cx+col,cy+row,fg)
        cx+=font.WIDTH
    return cx,cy


class ST7789Graphics:
    def __init__(self,display,background=0,text_color=0xFFFF):
        self.display=display; self.width,self.height=display.width,display.height
        self.buffer=bytearray(self.width*self.height*2); self.framebuf=_FrameBuffer(self.width,self.height,self.buffer)
        self.background,self.text_color=background,text_color; self._txrow=bytearray(self.width*2)
    @staticmethod
    def color565(r,g,b):return color565(r,g,b)
    def fill(self,color=None):self.framebuf.fill(self.background if color is None else color)
    def pixel(self,x,y,color=None):return self.framebuf.pixel(x,y,color) if color is not None else self.framebuf.pixel(x,y)
    def line(self,x1,y1,x2,y2,color=None):self.framebuf.line(x1,y1,x2,y2,self.text_color if color is None else color)
    def hline(self,x,y,w,color=None):self.framebuf.hline(x,y,w,self.text_color if color is None else color)
    def vline(self,x,y,h,color=None):self.framebuf.vline(x,y,h,self.text_color if color is None else color)
    def rect(self,x,y,w,h,color=None,fill=False):self.framebuf.rect(x,y,w,h,self.text_color if color is None else color,fill)
    def fill_rect(self,x,y,w,h,color=None):self.framebuf.fill_rect(x,y,w,h,self.text_color if color is None else color)
    def ellipse(self,x,y,xr,yr,color=None,fill=False,mask=15):self.framebuf.ellipse(x,y,xr,yr,self.text_color if color is None else color,fill,mask)
    def poly(self,x,y,coords,color=None,fill=False):self.framebuf.poly(x,y,coords,self.text_color if color is None else color,fill)
    def scroll(self,dx,dy):self.framebuf.scroll(dx,dy)
    def blit(self,source,x,y,key=-1,palette=None):self.framebuf.blit(source,x,y,key,palette)
    def text(self,string,x,y,color=None):self.framebuf.text(string,x,y,self.text_color if color is None else color)
    def draw_text(self,text,x,y,font,color=None,background=None):return _draw_bitmap(self.framebuf,text,x,y,font,self.text_color if color is None else color,background)
    def charset(self,font,pause=1,color=None,background=None):
        cols,rows=self.width//font.WIDTH,self.height//font.HEIGHT
        if not cols or not rows:return
        per=cols*rows; total=font.LAST-font.FIRST+1; start=0
        while start<total:
            self.fill(self.background if background is None else background)
            for slot in range(min(per,total-start)):
                code=font.FIRST+start+slot
                self.draw_text(chr(code),(slot%cols)*font.WIDTH,(slot//cols)*font.HEIGHT,font,color)
            self.show();start+=per
            if start<total and pause:time.sleep(pause)
    def draw_png(self,path,x=0,y=0):
        from PIL import Image
        im=Image.open(path).convert('RGBA')
        if im.width>self.width or im.height>self.height:raise ValueError('PNG must fit within framebuffer dimensions')
        for py in range(im.height):
            for px in range(im.width):
                r,g,b,a=im.getpixel((px,py))
                if not a or not(0<=x+px<self.width and 0<=y+py<self.height):continue
                if a<255:
                    old=self.framebuf.pixel(x+px,y+py); dr=((old>>11)&31)*255//31; dg=((old>>5)&63)*255//63; db=(old&31)*255//31
                    r=(r*a+dr*(255-a)+127)//255;g=(g*a+dg*(255-a)+127)//255;b=(b*a+db*(255-a)+127)//255
                self.framebuf.pixel(x+px,y+py,color565(r,g,b))
        return im.width,im.height
    image=draw_png
    def show(self,x=0,y=0,w=None,h=None):
        w=self.width if w is None else w;h=self.height if h is None else h
        x0,y0=max(0,x),max(0,y);x1,y1=min(self.width,x+w),min(self.height,y+h)
        if x1<=x0 or y1<=y0:return
        d=self.display; d._window(x0,y0,x1-x0,y1-y0); src=self.buffer; n=(x1-x0)*2
        for yy in range(y0,y1):
            start=(yy*self.width+x0)*2; row=memoryview(src)[start:start+n]
            # Original framebuffer bytes are little-endian RGB565; SPI is high byte first.
            for i in range(0,n,2):
                self._txrow[i]=row[i+1]; self._txrow[i+1]=row[i]
            d.spi.writebytes2(memoryview(self._txrow)[:n])
        d._select(False)


class EC11:
    _TRANSITIONS=(0,-1,1,0,1,0,0,-1,-1,0,0,1,0,1,-1,0)
    def __init__(self,a,b,sw=None,key0=None,pull=True,debounce_ms=30,steps_per_detent=4,gpio=None):
        if gpio is None:
            import wiringpi as gpio
        self.gpio=gpio; self.a,self.b,self.sw,self.key0=a,b,sw,key0
        self.debounce=debounce_ms/1000;self.steps_per_detent=max(1,steps_per_detent)
        for pin in (a,b,sw,key0):
            if pin is not None:
                gpio.pinMode(pin,gpio.INPUT)
                # wiringOP-Python exposes PUD_UP/PUD_DOWN on standard builds.
                if pull and hasattr(gpio,'pullUpDnControl') and hasattr(gpio,'PUD_UP'):
                    gpio.pullUpDnControl(pin,gpio.PUD_UP)
        self._old=(self._read(a)<<1)|self._read(b);self._accum=0
        self._sw_state=self._read(sw) if sw is not None else 1;self._sw_since=time.monotonic()
        self._key_state=self._read(key0) if key0 is not None else 1;self._key_since=time.monotonic()
    def _read(self,pin):return self.gpio.digitalRead(pin) if pin is not None else 1
    def poll(self):
        now=time.monotonic();cur=(self._read(self.a)<<1)|self._read(self.b)
        self._accum+=self._TRANSITIONS[(self._old<<2)|cur];self._old=cur;steps=0
        while self._accum>=self.steps_per_detent:steps+=1;self._accum-=self.steps_per_detent
        while self._accum<=-self.steps_per_detent:steps-=1;self._accum+=self.steps_per_detent
        pressed=False
        if self.sw is not None:
            val=self._read(self.sw)
            if val!=self._sw_state and now-self._sw_since>=self.debounce:
                self._sw_state=val;self._sw_since=now;pressed=(val==0)
        return steps,pressed
    def poll_key0(self):
        if self.key0 is None:return False
        now=time.monotonic();val=self._read(self.key0)
        if val!=self._key_state and now-self._key_since>=self.debounce:
            self._key_state=val;self._key_since=now;return val==0
        return False
