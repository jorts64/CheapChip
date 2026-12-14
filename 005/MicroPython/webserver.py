import network
import socket
import machine
import time
import os
import re
import esp32
# ============================================================
# CONFIGURACIÓN
# ============================================================
WIFI_SSID = "NombreDeRed"			# CAMBIAR
WIFI_PASSWORD = "ContraseñaDeRed"	# CAMBIAR
HTTP_PORT = 80
WEB_ROOT = "/web"
CHUNK_SIZE = 4096
# ============================================================
# GPIO
# ============================================================
# Entradas digitales con pull-up interno
gpio4 = machine.Pin(4, machine.Pin.IN, machine.Pin.PULL_UP)
gpio5 = machine.Pin(5, machine.Pin.IN, machine.Pin.PULL_UP)
gpio6 = machine.Pin(6, machine.Pin.IN, machine.Pin.PULL_UP)
# Salida digital
gpio11 = machine.Pin(11, machine.Pin.OUT)
gpio11.value(0)
# PWM GPIO12
pwm12 = machine.PWM(
    machine.Pin(12),
    freq=1000,
    duty=0
)
pwm12_value = 0
# ============================================================
# ADC GPIO1
# ============================================================
adc1 = machine.ADC(machine.Pin(1))
# En este firmware, no configurar WIDTH_12BIT.
# La lectura ADC se obtiene directamente.
try:
    adc1.atten(machine.ADC.ATTN_11DB)
except AttributeError:
    pass
# ============================================================
# TIEMPO
# ============================================================
start_time = time.ticks_ms()
# ============================================================
# WIFI
# ============================================================
def wifi_connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando a WiFi...")
        wlan.connect(
            WIFI_SSID,
            WIFI_PASSWORD
        )
        timeout = 20
        while not wlan.isconnected() and timeout > 0:
            time.sleep(1)
            print(".", end="")
            timeout -= 1
        print()
    if wlan.isconnected():
        print("WiFi conectado")
        print("IP:", wlan.ifconfig()[0])
    else:
        print("ERROR: no se pudo conectar a WiFi")
    return wlan
wlan = wifi_connect()
# ============================================================
# FILESYSTEM
# ============================================================
def filesystem_info():
    st = os.statvfs("/")
    block_size = st[0]
    total_blocks = st[2]
    free_blocks = st[3]
    total = block_size * total_blocks
    free = block_size * free_blocks
    used = total - free
    print()
    print("Filesystem")
    print("----------")
    print("Total :", total // 1024, "KB")
    print("Usado :", used // 1024, "KB")
    print("Libre :", free // 1024, "KB")
    print()
filesystem_info()
# ============================================================
# ADC
# ============================================================
def read_adc1():
    return adc1.read()
def adc1_voltage():
    return adc1.read_uv() / 1000000
# ============================================================
# UPTIME
# ============================================================
def uptime():
    ms = time.ticks_diff(
        time.ticks_ms(),
        start_time
    )
    seconds = ms // 1000
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60
    return "{:02d}:{:02d}:{:02d}".format(
        hours,
        minutes,
        seconds
    )
# ============================================================
# TOKENS HTML
# ============================================================
def token_value(token):
    # -------------------------
    # GPIO digitales
    # -------------------------
    if token == "GPIO:4":
        return str(gpio4.value())
    if token == "GPIO:5":
        return str(gpio5.value())
    if token == "GPIO:6":
        return str(gpio6.value())
    if token == "GPIO:11":
        return str(gpio11.value())
    # -------------------------
    # PWM
    # -------------------------
    if token == "PWM:12":
        return str(pwm12_value)
    # -------------------------
    # ADC
    # -------------------------
    if token == "ADC:1":
        return str(read_adc1())
    if token == "ADCV:1":
        return "{:.3f}".format(
            adc1_voltage()
        )
    # -------------------------
    # Sistema
    # -------------------------
    if token == "IP":
        if wlan.isconnected():
            return wlan.ifconfig()[0]
        return "0.0.0.0"
    if token == "TEMP":
        try:
            temperature = esp32.mcu_temperature()
            return "{:.1f}".format(
                temperature
            )
        except Exception:
            return "?"
    if token == "UPTIME":
        return uptime()
    # -------------------------
    # Desconocido
    # -------------------------
    return "{{" + token + "}}"
# ============================================================
# PROCESAMIENTO HTML
# ============================================================
token_re = re.compile(
    rb"\{\{([^}]+)\}\}"
)
def process_html(data):
    def replace(match):
        token = match.group(1).decode()
        value = token_value(token)
        return value.encode()
    return token_re.sub(
        replace,
        data
    )
# ============================================================
# MIME
# ============================================================
def content_type(path):
    path = path.lower()
    if path.endswith(".html"):
        return "text/html; charset=utf-8"
    if path.endswith(".css"):
        return "text/css; charset=utf-8"
    if path.endswith(".js"):
        return "application/javascript; charset=utf-8"
    if path.endswith(".json"):
        return "application/json; charset=utf-8"
    if path.endswith(".png"):
        return "image/png"
    if path.endswith(".jpg"):
        return "image/jpeg"
    if path.endswith(".jpeg"):
        return "image/jpeg"
    if path.endswith(".gif"):
        return "image/gif"
    if path.endswith(".svg"):
        return "image/svg+xml"
    if path.endswith(".ico"):
        return "image/x-icon"
    if path.endswith(".webp"):
        return "image/webp"
    return "application/octet-stream"
# ============================================================
# ENVÍO
# ============================================================
def send_all(client, data):
    total = len(data)
    sent = 0
    while sent < total:
        n = client.send(
            data[sent:]
        )
        if n is None:
            n = 0
        if n <= 0:
            raise OSError(
                "Connection closed"
            )
        sent += n
# ============================================================
# JSON
# ============================================================
def json_response(client, text):
    data = text.encode()
    header = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: application/json\r\n"
        "Content-Length: {}\r\n"
        "Cache-Control: no-cache\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).format(len(data))
    send_all(
        client,
        header.encode()
    )
    send_all(
        client,
        data
    )
# ============================================================
# API
# ============================================================
def get_query(path):
    result = {}
    if "?" not in path:
        return result
    query = path.split("?", 1)[1]
    for item in query.split("&"):
        if "=" in item:
            key, value = item.split(
                "=",
                1
            )
            result[key] = value
    return result
def handle_api(client, path):
    # ========================================================
    # PWM GPIO12
    # ========================================================
    if path.startswith("/api/pwm"):
        params = get_query(path)
        try:
            value = int(
                params.get(
                    "value",
                    "0"
                )
            )
            # Limitar 0..100
            if value < 0:
                value = 0
            if value > 100:
                value = 100
            global pwm12_value
            pwm12_value = value
            # Convertir porcentaje a 0..1023
            duty = int(
                value * 1023 / 100
            )
            pwm12.duty(duty)
            json_response(
                client,
                '{{"ok":true,"pwm":{}}}'.format(
                    value
                )
            )
        except Exception:
            json_response(
                client,
                '{"ok":false}'
            )
        return True
    # ========================================================
    # GPIO11
    # ========================================================
    if path.startswith("/api/gpio11"):
        params = get_query(path)
        try:
            value = int(
                params.get(
                    "value",
                    "0"
                )
            )
            value = 1 if value else 0
            gpio11.value(value)
            json_response(
                client,
                '{{"ok":true,"gpio11":{}}}'.format(
                    value
                )
            )
        except Exception:
            json_response(
                client,
                '{"ok":false}'
            )
        return True
    # ========================================================
    # ADC1
    # ========================================================
    if path == "/api/adc":
        raw = read_adc1()
        voltage = adc1_voltage()
        json_response(
            client,
            '{{"adc":{},"voltage":{:.3f}}}'.format(
                raw,
                voltage
            )
        )
        return True
    # ========================================================
    # ESTADO GENERAL
    # ========================================================
    if path == "/api/status":
        json_response(
            client,
            (
                '{{'
                '"gpio4":{},'
                '"gpio5":{},'
                '"gpio6":{},'
                '"gpio11":{},'
                '"pwm12":{},'
                '"adc1":{},'
                '"voltage":{:.3f}'
                '}}'
            ).format(
                gpio4.value(),
                gpio5.value(),
                gpio6.value(),
                gpio11.value(),
                pwm12_value,
                read_adc1(),
                adc1_voltage()
            )
        )
        return True
    return False
# ============================================================
# 404
# ============================================================
def send_404(client):
    body = b"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>404</title>
</head>
<body>
<h1>404 - Not Found</h1>
</body>
</html>
"""
    header = (
        "HTTP/1.1 404 Not Found\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        "Content-Length: {}\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).format(len(body))
    send_all(
        client,
        header.encode()
    )
    send_all(
        client,
        body
    )
# ============================================================
# HTML
# ============================================================
def send_html(client, filename):
    with open(filename, "rb") as f:
        data = f.read()
    data = process_html(data)
    header = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        "Content-Length: {}\r\n"
        "Cache-Control: no-cache\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).format(len(data))
    send_all(
        client,
        header.encode()
    )
    send_all(
        client,
        data
    )
# ============================================================
# ARCHIVOS ESTÁTICOS
# ============================================================
def send_static(client, filename, path):
    size = os.stat(filename)[6]
    mime = content_type(path)
    header = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: {}\r\n"
        "Content-Length: {}\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).format(
        mime,
        size
    )
    send_all(
        client,
        header.encode()
    )
    with open(filename, "rb") as f:
        while True:
            data = f.read(
                CHUNK_SIZE
            )
            if not data:
                break
            send_all(
                client,
                data
            )
# ============================================================
# PETICIÓN HTTP
# ============================================================
def handle_request(client):
    request = client.recv(2048)
    if not request:
        return
    first_line = request.split(
        b"\r\n",
        1
    )[0]
    parts = first_line.split()
    if len(parts) < 2:
        return
    method = parts[0]
    path = parts[1].decode()
    print(method, path)
    if method != b"GET":
        send_all(
            client,
            b"HTTP/1.1 405 Method Not Allowed\r\n"
            b"Connection: close\r\n"
            b"\r\n"
        )
        return
    # API
    if path.startswith("/api/"):
        if not handle_api(
            client,
            path
        ):
            send_404(client)
        return
    # Separar query para archivos normales
    if "?" in path:
        path = path.split(
            "?",
            1
        )[0]
    # Seguridad
    if ".." in path:
        send_404(client)
        return
    # Raíz
    if path == "/":
        path = "/index.html"
    filename = WEB_ROOT + path
    # Comprobar archivo
    try:
        os.stat(filename)
    except OSError:
        send_404(client)
        return
    # HTML
    if path.lower().endswith(".html"):
        send_html(
            client,
            filename
        )
    else:
        send_static(
            client,
            filename,
            path
        )
# ============================================================
# SERVIDOR
# ============================================================
addr = socket.getaddrinfo(
    "0.0.0.0",
    HTTP_PORT
)[0][-1]
server = socket.socket()
server.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)
server.bind(addr)
server.listen(2)
print()
print("==============================")
print("Servidor HTTP")
print("==============================")
if wlan.isconnected():
    print(
        "http://" +
        wlan.ifconfig()[0]
    )
print("==============================")
# ============================================================
# LOOP
# ============================================================
while True:
    client = None
    try:
        client, address = server.accept()
        print(
            "Cliente:",
            address
        )
        handle_request(
            client
        )
    except Exception as e:
        print(
            "HTTP error:",
            e
        )
    finally:
        if client is not None:
            try:
                client.close()
            except Exception:
                pass
