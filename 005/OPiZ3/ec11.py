"""Polling quadrature decoder and push switch for EC11, using wiringpi wPi pins."""
import time

class EC11:
    _TRANSITIONS = (0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0)
    def __init__(self, gpio, a, b, sw=None, debounce_ms=3, active_low=True):
        self.gpio, self.a, self.b, self.sw = gpio, a, b, sw
        self.debounce = debounce_ms / 1000
        self.active_low = active_low
        for pin in (a,b) + ((sw,) if sw is not None else ()):
            gpio.pinMode(pin, gpio.INPUT)
        self._state = (gpio.digitalRead(a)<<1) | gpio.digitalRead(b)
        self._accum = 0
        self._last_edge = 0
        self._last_button = 1 if sw is not None else None
    def _pressed(self, level): return (level == 0) if self.active_low else (level == 1)
    def read(self):
        """Return (detents, pressed_event); call frequently (e.g. every 1-5 ms)."""
        now=time.monotonic(); state=(self.gpio.digitalRead(self.a)<<1)|self.gpio.digitalRead(self.b)
        step=self._TRANSITIONS[(self._state<<2)|state]
        if step and now-self._last_edge >= self.debounce:
            self._accum += step; self._last_edge=now
        self._state=state
        detents=0
        # EC11 commonly has four transitions per detent. Adjust divisor if needed.
        if abs(self._accum)>=4:
            detents=1 if self._accum>0 else -1; self._accum=0
        pressed=False
        if self.sw is not None:
            level=self.gpio.digitalRead(self.sw)
            if self._last_button is not None and level != self._last_button and now-self._last_edge >= self.debounce:
                pressed=self._pressed(level)
            self._last_button=level
        return detents, pressed
