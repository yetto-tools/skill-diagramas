"""Dibujo de chips DIP y de placas (Pico, ESP32-DevKitC, NodeMCU) vistos desde arriba, con una pastilla de color en cada pata usada."""
from . import datos as D
from .hoja import COLOR_TIPO, MONO, MUTE, pastilla

PITCH = 22


def _geom_dip(d):
    n = len(d["pines"])
    return n // 2


def dibujar_dip(h, d, cx, top, usados=None, completo=False, ancho_pastilla=82):
    """DIP visto desde arriba: cuerpo negro, muesca arriba, punto amarillo en el pin 1, patillas plateadas.
    usados: {n: (color, texto)} pastillas a dibujar. completo=True pone una pastilla de color por tipo en TODAS las patas.
    Devuelve {"y": {n: y}, "izq": x exterior izquierdo de las pastillas, "der": ..., "x0", "x1", "top", "bottom"}."""
    filas = _geom_dip(d)
    ancho = 120
    alto = filas * PITCH + 16
    x0 = cx - ancho / 2
    h.rect(x0, top, ancho, alto, "#111827", "#000", 1.5, 5)
    h.add(f'<path d="M{cx-9},{top} a9,9 0 0 0 18,0" fill="#4b5563"/>')
    h.circ(x0 + 12, top + 14, 3.2, "#facc15")
    h.txt(cx, top + alto / 2 + 5, d["nombre"].replace("PIC16", "16").replace("PICAXE-", ""), 16 if filas > 4 else 13, "#f8fafc", "middle", "bold", MONO)
    ys = {}
    pills = dict(usados or {})
    if completo:
        for p in d["pines"]:
            pills.setdefault(p["n"], (COLOR_TIPO[p["tipo"]], f"{p['n']} {p['nombre']}"))
    for p in d["pines"]:
        lado, fila = D.posicion(d, p)
        y = top + 8 + PITCH / 2 + fila * PITCH
        ys[p["n"]] = y
        izq = lado == "izq"
        h.rect(x0 - 10 if izq else x0 + ancho, y - 4, 10, 8, "url(#metal)", "#6b7280", 0.8, 1.5)
        if p["n"] not in pills:
            h.txt(x0 + (6 if izq else ancho - 6), y + 3.5, str(p["n"]), 9, "#94a3b8", "start" if izq else "end", "normal", MONO)
    for n, (color, texto) in pills.items():
        lado, _ = D.posicion(d, D.pin(d, n))
        borde = (x0 - 14) if lado == "izq" else (x0 + ancho + 14)
        pastilla(h, borde, ys[n], ancho_pastilla, color, texto, -1 if lado == "izq" else 1)
    return {"y": ys, "izq": x0 - 14 - ancho_pastilla, "der": x0 + ancho + 14 + ancho_pastilla, "x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + alto}


# ---------------------------------------------------------------------------------------------- placas
ESTILOS = {
    "pico": dict(pcb="#1f8a4c", borde="#14532d", ancho=170, pad_top=64, pad_bot=44, texto="#f0fdf4"),
    "esp32-devkitc": dict(pcb="#0f172a", borde="#020617", ancho=170, pad_top=150, pad_bot=70, texto="#e2e8f0"),
    "nodemcu": dict(pcb="#1e293b", borde="#020617", ancho=170, pad_top=132, pad_bot=70, texto="#e2e8f0"),
}


def _usb_micro(h, cx, y, arriba):
    """Conector micro-USB metalico en el borde superior (arriba=True) o inferior de la placa; y es el borde."""
    y0 = y - 4 if arriba else y - 22
    h.rect(cx - 22, y0, 44, 26, "url(#metal)", "#6b7280", 1.2, 3)
    h.rect(cx - 15, y0 + (8 if arriba else 3), 30, 12, "#111827", "#374151", 1, 2)
    h.txt(cx, y0 + (21 if arriba else 36), "micro-USB", 8.5, "#cbd5e1", "middle", "normal")


def _boton(h, x, y, etq, color="#d1d5db"):
    h.rect(x - 11, y - 8, 22, 16, "#475569", "#0f172a", 1, 3)
    h.circ(x, y, 5, color, "#6b7280", 1)
    h.txt(x, y + 22, etq, 9, "#cbd5e1", "middle", "normal")


def _modulo_wifi(h, cx, y, nombre):
    """Modulo ESP-WROOM/ESP-12E: zona de antena (pistas) arriba y caja metalica con su nombre."""
    h.rect(cx - 52, y, 104, 34, "#0b3d2e", "#052e16", 1, 2)
    h.add(f'<polyline points="{cx-44},{y+26} {cx-44},{y+8} {cx-32},{y+8} {cx-32},{y+26} {cx-20},{y+26} {cx-20},{y+8} {cx-8},{y+8} {cx-8},{y+26} {cx+4},{y+26} {cx+4},{y+8} {cx+16},{y+8} {cx+16},{y+26} {cx+28},{y+26} {cx+28},{y+8} {cx+40},{y+8}" fill="none" stroke="#d6b25e" stroke-width="2"/>')
    h.rect(cx - 52, y + 34, 104, 62, "url(#metal)", "#6b7280", 1.2, 3)
    h.txt(cx, y + 60, nombre, 9.5 if len(nombre) > 10 else 11, "#1f2937", "middle", "bold")
    h.txt(cx, y + 76, "módulo Wi-Fi", 9.5, "#374151", "middle")


def dibujar_modulo(h, d, cx, top, usados=None, completo=False, ancho_pastilla=None):
    """Placa vista desde arriba con su PCB, USB, botones y modulo, y una fila de pads por lado. Misma devolucion que dibujar_dip."""
    est = ESTILOS[d["dibujo"]["estilo"]]
    ancho_pastilla = ancho_pastilla or (96 if d.get("numerar") else 78)
    filas = max(p["fila"] for p in d["pines"]) + 1
    ancho = est["ancho"]
    x0, x1 = cx - ancho / 2, cx + ancho / 2
    alto = est["pad_top"] + filas * PITCH + est["pad_bot"]
    h.rect(x0, top, ancho, alto, est["pcb"], est["borde"], 2, 10)
    arriba_usb = d["dibujo"]["usb"] == "arriba"
    estilo = d["dibujo"]["estilo"]
    if estilo == "pico":
        _usb_micro(h, cx, top, True)
        _boton(h, x0 + 34, top + 46, "BOOTSEL", "#f8fafc")
        h.rect(cx - 22, top + est["pad_top"] + 8 * PITCH + 4, 44, 44, "#0b1120", "#334155", 1.2, 3)
        h.txt(cx, top + est["pad_top"] + 8 * PITCH + 30, "RP2040", 11, "#94a3b8", "middle", "bold")
        for i in range(3):
            h.circ(cx - 14 + i * 14, top + alto - 14, 3, "url(#oro)")
        h.txt(cx, top + alto - 26, "SWD", 8.5, "#bbf7d0", "middle")
        h.txt(cx, top + est["pad_top"] + 5 * PITCH, "Raspberry Pi Pico", 11, est["texto"], "middle", "bold")
    else:
        _modulo_wifi(h, cx, top + 12, "ESP32-WROOM-32E" if estilo == "esp32-devkitc" else "ESP-12E")
        _usb_micro(h, cx, top + alto, False)
        if estilo == "esp32-devkitc":
            _boton(h, cx - 52, top + alto - 24, "EN")
            _boton(h, cx + 52, top + alto - 24, "BOOT")
            h.txt(cx, top + est["pad_top"] - 10, "ESP32-DevKitC V4", 11, est["texto"], "middle", "bold")
        else:
            _boton(h, cx - 52, top + alto - 24, "RST")
            _boton(h, cx + 52, top + alto - 24, "FLASH")
            h.txt(cx, top + est["pad_top"] - 8, "NodeMCU v1.0", 11, est["texto"], "middle", "bold")
        h.rect(cx - 16, top + est["pad_top"] + filas * PITCH - 40, 32, 32, "#0b1120", "#334155", 1, 2)
        h.txt(cx, top + est["pad_top"] + filas * PITCH - 20, "CP210x", 8, "#94a3b8", "middle")
    ys = {}
    pills = dict(usados or {})
    if completo:
        for p in d["pines"]:
            pills.setdefault(p["n"], (COLOR_TIPO[p["tipo"]], f"{p['n']} {p['nombre']}" if d.get("numerar") else f"{p['nombre']}"))
    for p in d["pines"]:
        y = top + est["pad_top"] + PITCH / 2 + p["fila"] * PITCH
        ys[p["n"]] = y
        izq = p["lado"] == "izq"
        px = x0 + 9 if izq else x1 - 9
        h.circ(px, y, 5, "url(#oro)", "#92400e", 0.8)
        h.circ(px, y, 1.8, est["pcb"])
        if p["n"] not in pills and d.get("numerar"):
            h.txt(px + (11 if izq else -11), y + 3.5, str(p["n"]), 9, "#cbd5e1", "start" if izq else "end", "normal", MONO)
        elif p["n"] not in pills:
            h.txt(px + (11 if izq else -11), y + 3.5, p["nombre"], 8.5, "#94a3b8", "start" if izq else "end", "normal", MONO)
    for n, (color, texto) in pills.items():
        p = D.pin(d, n)
        borde = (x0 - 4) if p["lado"] == "izq" else (x1 + 4)
        pastilla(h, borde, ys[n], ancho_pastilla, color, texto, -1 if p["lado"] == "izq" else 1)
    return {"y": ys, "izq": x0 - 4 - ancho_pastilla, "der": x1 + 4 + ancho_pastilla, "x0": x0, "x1": x1, "top": top, "bottom": top + alto}


def dibujar(h, d, cx, top, usados=None, completo=False):
    return (dibujar_modulo if d["tipo"] == "modulo" else dibujar_dip)(h, d, cx, top, usados, completo)
