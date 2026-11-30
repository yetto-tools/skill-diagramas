"""Motor de montaje: describes QUE se conecta a cada pata y el motor dibuja el chip o la placa, los cables de colores por carriles, las piezas,
la tabla «pata -> que es -> a donde va» y los pasos.

    m = Montaje("T01-led", pic, "T01 · Parpadeo", "PDIP40 · INTOSC 4 MHz", fuente="externa")
    m.pullup("MCLR")                 # no hace falta en placas; en un PIC con MCLRE activo, 10 kΩ a VDD
    m.vdd(11, 32); m.gnd(12, 31)     # todas las patas de alimentacion
    m.led(19, sonda=True)            # RD0 -> 330 Ω -> LED -> GND, con la sonda del osciloscopio
    m.pasos = [...]; m.avisos = [...]
    m.guardar("salida")

Disposicion: rieles VDD (rojo, arriba) y GND (oscuro, abajo); cada cable sale del borde exterior de su pastilla, corre por un carril vertical
y llega al riel. Las cadenas (resistencia -> LED -> tierra) van en horizontal por la fila de su pata. Los cruces se leen como puentes (halo blanco).
"""
import os
import textwrap

from . import datos as D
from . import piezas as P
from . import placas
from .hoja import C_GND, C_OUT, C_RESET, C_RX, C_SIG, C_TX, C_VDD, COLOR_TIPO, MUTE, TXT, Hoja

CH = 194          # de la pastilla al final de una cadena resistencia -> LED
CARRIL = 30       # separacion entre carriles verticales
BUS_ARRIBA = 34


class Montaje:
    def __init__(self, id_, d, titulo, subtitulo, fuente="externa", etq_fuente="3,3 V"):
        """fuente: «externa» (se dibuja una fuente y un condensador de desacoplo) o «modulo» (la placa se alimenta por USB y sus pines 3V3/GND son los rieles)."""
        self.id, self.d, self.titulo, self.subtitulo, self.fuente, self.etq_fuente = id_, d, titulo, subtitulo, fuente, etq_fuente
        self.items, self.pasos, self.avisos, self.extra_tabla = [], [], [], []

    # ---- descripcion
    def _n(self, pin):
        return D.pin(self.d, pin)["n"]

    def vdd(self, *pines):
        for p in pines:
            self.items.append(dict(k="vdd", n=self._n(p)))

    def gnd(self, *pines):
        for p in pines:
            self.items.append(dict(k="gnd", n=self._n(p)))

    def pullup(self, pin, valor="10k"):
        self.items.append(dict(k="pullup", n=self._n(pin), v=valor))

    def led(self, pin, valor="330", sonda=False, canal="CH1"):
        self.items.append(dict(k="led", n=self._n(pin), v=valor, sonda=sonda, canal=canal))

    def pulsador(self, pin, pullup_interno=True):
        self.items.append(dict(k="pulsador", n=self._n(pin), interno=pullup_interno))

    def usb_serie(self, tx, rx):
        """Adaptador USB-serie: TX del chip a RXD, RX del chip desde TXD. Se dibuja a la derecha."""
        self.items.append(dict(k="usb", n=self._n(tx), rx=self._n(rx)))

    # ---- geometria
    def _lado(self, n):
        return D.posicion(self.d, D.pin(self.d, n))[0]

    def _numerado(self):
        """En un DIP y en el Pico los numeros de pata son los reales; en el ESP32 y el NodeMCU el dibujo solo usa los nombres impresos en la placa."""
        return self.d["tipo"] == "dip" or bool(self.d.get("numerar"))

    def _nombre(self, n):
        p = D.pin(self.d, n)
        return "MCLR" if "MCLR" in p["funciones"] else p["nombre"]

    def _etq(self, n):
        return f"{n} {self._nombre(n)}" if self._numerado() else self._nombre(n)

    def _pill(self, it):
        color = {"vdd": C_VDD, "gnd": C_GND, "pullup": C_RESET, "led": C_OUT, "pulsador": C_SIG, "usb": C_TX}[it["k"]]
        return color, self._etq(it["n"])

    def dibujar(self):
        d = self.d
        modulo = d["tipo"] == "modulo"
        usados = {}
        for it in self.items:
            usados[it["n"]] = self._pill(it)
            if it["k"] == "usb":
                usados[it["rx"]] = (C_RX, self._etq(it["rx"]))
        lados = {"izq": [], "der": []}
        for it in self.items:
            lados[self._lado(it["n"])].append(it)
        # carriles por lado: los cables que suben o bajan
        def carriles(lado):
            its = lados[lado]
            ups = [i for i in its if i["k"] in ("vdd", "pullup")]
            downs = [i for i in its if i["k"] in ("gnd",)]
            return len(ups) + len(downs)
        cadena = {l: any(i["k"] in ("led", "pulsador") for i in lados[l]) for l in lados}
        usb = [i for i in self.items if i["k"] == "usb"]
        ext = {}
        for l in ("izq", "der"):
            ext[l] = (CH if cadena[l] else 0) + CARRIL * (carriles(l) + 1) + 90
        if usb:
            ext[self._lado(usb[0]["n"])] += 230
        if self.fuente == "externa":
            ext["der"] += 170
        pw = 82 if not modulo else (96 if d.get("numerar") else 78)
        cw = 170 if modulo else 120
        cx = 20 + ext["izq"] + pw + 14 + cw / 2
        ancho = int(cx + cw / 2 + 14 + pw + ext["der"] + 20)
        TOP = 70
        h = Hoja(10, 10, "", "")
        g = placas.dibujar(h, d, cx, TOP, usados)  # geometria de prueba
        bajo = g["bottom"]
        # sitio para la caja de la sonda debajo de la cadena
        for it in self.items:
            if it["k"] == "led" and it["sonda"]:
                bajo = max(bajo, g["y"][it["n"]] + 46 + 54 + 18)
        bus_abajo = bajo + 46
        alto_diag = bus_abajo + 60
        # ---- hoja real
        h = Hoja(ancho, alto_diag, self.titulo, self.subtitulo)
        usa_vdd = self.fuente == "externa" or any(i["k"] in ("vdd", "pullup", "usb") for i in self.items)
        if usa_vdd:
            h.rect(30, BUS_ARRIBA - 3, ancho - 60, 7, C_VDD, "none", 0, 3)
            h.txt(36, BUS_ARRIBA - 12, "Riel VDD (" + ("+3,3 V de la placa" if self.fuente == "modulo" else self.etq_fuente) + ")", 12, C_VDD, "start", "bold")
        h.rect(30, bus_abajo - 3, ancho - 60, 7, C_GND, "none", 0, 3)
        h.txt(36, bus_abajo + 24, "Riel GND (0 V)", 12, C_GND, "start", "bold")
        g = placas.dibujar(h, d, cx, TOP, usados)
        Y = g["y"]
        xo = {"izq": g["izq"], "der": g["der"]}
        sg = {"izq": -1, "der": 1}
        # carriles: primero los de pegarse a la pastilla; la cadena ocupa hasta xo +/- CH
        lane = {}
        for l in ("izq", "der"):
            base = xo[l] + sg[l] * ((CH + 6) if cadena[l] else 0)
            its = lados[l]
            ups = sorted([i for i in its if i["k"] in ("vdd", "pullup")], key=lambda i: -Y[i["n"]])
            downs = sorted([i for i in its if i["k"] == "gnd"], key=lambda i: Y[i["n"]])
            k = 1
            for i in ups + downs:
                lane[id(i)] = base + sg[l] * CARRIL * k
                k += 1
        for it in self.items:
            n, y, l = it["n"], Y[it["n"]], self._lado(it["n"])
            s, x0 = sg[l], xo[l]
            color, _ = self._pill(it)
            if it["k"] == "vdd":
                x = lane[id(it)]
                h.cable([(x0, y), (x, y), (x, BUS_ARRIBA)], C_VDD)
                h.nodo(x, BUS_ARRIBA, C_VDD)
            elif it["k"] == "gnd":
                x = lane[id(it)]
                h.cable([(x0, y), (x, y), (x, bus_abajo)], C_GND)
                h.nodo(x, bus_abajo, C_GND)
            elif it["k"] == "pullup":
                x = lane[id(it)]
                h.cable([(x0, y), (x, y), (x, BUS_ARRIBA)], C_RESET)
                P.resistencia(h, x, min((BUS_ARRIBA + y) / 2, 64), it["v"], True, etq_pos="izq" if s < 0 else "der")
                h.nodo(x, BUS_ARRIBA, C_VDD)
            elif it["k"] == "led":
                x_fin = x0 + s * (CH - 0)
                xj, xr, xl = x0 + s * 24, x0 + s * 74, x0 + s * 144
                # señal (color de la funcion) hasta el anodo; desde el catodo el cable es de tierra
                h.cable([(x0, y), (xl - s * 36, y)], C_OUT)
                h.cable([(xl + s * 26, y), (x_fin, y), (x_fin, bus_abajo)], C_GND)
                h.nodo(x_fin, bus_abajo, C_GND)
                P.resistencia(h, xr, y, it["v"], etq_pos="abajo")
                P.led(h, xl, y, "LED", espejo=(s > 0))
                if it["sonda"]:
                    h.nodo(xj, y, C_OUT)
                    P.sonda(h, xj, y, it["canal"], x_fin - s * 32, bus_abajo, lado=s)
            elif it["k"] == "pulsador":
                xb, x_fin = x0 + s * 80, x0 + s * (CH - 0)
                h.cable([(x0, y), (xb - s * 22, y)], C_SIG)
                h.cable([(xb + s * 22, y), (x_fin, y), (x_fin, bus_abajo)], C_GND)
                P.pulsador(h, xb, y, "Pulsador")
                h.nodo(x_fin, bus_abajo, C_GND)
                h.txt(xb, y + 46, "pull-up interna" if it["interno"] else "", 10.5, MUTE, "middle")
            elif it["k"] == "usb":
                self._usb(h, it, g, xo, sg, bus_abajo, l, lane)
        if self.fuente == "externa":
            xs = ancho - 130
            (px, py), (nx, ny) = P.fuente(h, xs - 55, (BUS_ARRIBA + bus_abajo) / 2 - 20, self.etq_fuente)
            h.cable([(px, py), (px, BUS_ARRIBA)], C_VDD)
            h.cable([(nx, ny), (nx, bus_abajo)], C_GND)
            h.nodo(px, BUS_ARRIBA, C_VDD)
            h.nodo(nx, bus_abajo, C_GND)
            xc = xs - 120
            ym = (BUS_ARRIBA + bus_abajo) / 2
            h.cable([(xc, BUS_ARRIBA), (xc, ym - 30)], C_VDD)
            h.cable([(xc, ym + 30), (xc, bus_abajo)], C_GND)
            h.nodo(xc, BUS_ARRIBA, C_VDD)
            h.nodo(xc, bus_abajo, C_GND)
            P.condensador(h, xc, ym, "100 nF")
        h.txt(34, alto_diag - 8, "Vista desde arriba. " + ("Muesca y punto amarillo = pin 1 (arriba a la izquierda)." if d["tipo"] == "dip" else "USB " + d["dibujo"]["usb"] + "."), 11.5, MUTE)
        return h, ancho, alto_diag

    def _usb(self, h, it, g, xo, sg, bus_abajo, lado, lane):
        """Adaptador USB-serie a un lado: elbows desde las dos patas hasta su cabecera (3V3, TXD, RXD, GND)."""
        Y = g["y"]
        s = sg[lado]
        ytx, yrx = Y[it["n"]], Y[it["rx"]]
        ym = (ytx + yrx) / 2 - 33
        mx = xo[lado] + s * 150 if s > 0 else xo[lado] - 150 - 130
        pins = [("3V3", C_VDD), ("TXD", C_RX), ("RXD", C_TX), ("GND", C_GND)]
        ys = P.modulo_usb(h, mx, ym, pins)
        borde = mx - 6 if s > 0 else mx + 130 + 0
        # TX del chip -> RXD ; RX del chip <- TXD
        h.cable([(xo[lado], ytx), (xo[lado] + s * 40, ytx), (xo[lado] + s * 40, ys[2]), (borde, ys[2])], C_TX)
        h.cable([(xo[lado], yrx), (xo[lado] + s * 70, yrx), (xo[lado] + s * 70, ys[1]), (borde, ys[1])], C_RX)
        # 3V3 y GND del adaptador a los rieles
        x3 = xo[lado] + s * 110
        h.cable([(borde, ys[0]), (x3, ys[0]), (x3, 34)], C_VDD)
        h.nodo(x3, 34, C_VDD)
        xg = xo[lado] + s * 130
        h.cable([(borde, ys[3]), (xg, ys[3]), (xg, bus_abajo)], C_GND)
        h.nodo(xg, bus_abajo, C_GND)

    # ---- tabla y pagina
    def _tabla(self):
        d = self.d
        filas = []
        def nom(n):
            p = D.pin(d, n)
            return f"MCLR ({p['nombre']})" if "MCLR" in p["funciones"] and p["nombre"] != "MCLR" else p["nombre"]

        def num(n):
            return str(n) if self._numerado() else D.pin(d, n)["nombre"]
        grupos = {}
        for it in self.items:
            grupos.setdefault(it["k"], []).append(it)
        if "pullup" in grupos:
            for it in grupos["pullup"]:
                filas.append((num(it["n"]), C_RESET, nom(it["n"]), f"{P.ETIQUETA[it['v']]} a VDD"))
        if "vdd" in grupos:
            ns = [i["n"] for i in grupos["vdd"]]
            filas.append((" y ".join(num(n) for n in ns), C_VDD, "/".join(sorted({nom(n) for n in ns})), "riel rojo (VDD)"))
        if "gnd" in grupos:
            ns = [i["n"] for i in grupos["gnd"]]
            filas.append((" y ".join(num(n) for n in ns), C_GND, "/".join(sorted({nom(n) for n in ns})), "riel oscuro (GND)"))
        for it in grupos.get("led", []):
            filas.append((num(it["n"]), C_OUT, nom(it["n"]) + " (salida)", f"{P.ETIQUETA[it['v']]} → LED → GND"))
        for it in grupos.get("pulsador", []):
            filas.append((num(it["n"]), C_SIG, nom(it["n"]) + " (entrada)", "pulsador a GND" + (" (pull-up interna)" if it["interno"] else "")))
        for it in grupos.get("usb", []):
            filas.append((num(it["n"]), C_TX, nom(it["n"]) + " (TX)", "RXD del adaptador"))
            filas.append((num(it["rx"]), C_RX, nom(it["rx"]) + " (RX)", "TXD del adaptador"))
        return filas + self.extra_tabla

    def guardar(self, salida, ancho_pagina=1280):
        h, ancho_d, alto_d = self.dibujar()
        tabla = self._tabla()
        col_x = 24 + ancho_d + 28
        total = max(ancho_pagina, col_x + 470)
        col_w = total - col_x - 24
        lineas = []
        for i, p in enumerate(self.pasos, 1):
            lineas.append((i, textwrap.wrap(p, int(col_w / 6.3))))
        alto_col = 40 + 24 * len(tabla) + 40 + sum(18 * len(e) + 8 for _, e in lineas) + 40 + sum(18 * len(textwrap.wrap(a, int(col_w / 6.3))) + 6 for a in self.avisos) + 20
        alto = max(84 + alto_d + 24, 84 + alto_col + 24)
        pg = Hoja(total, alto, self.titulo, self.subtitulo)
        pg.txt(24, 38, self.titulo, 22, "#0f172a", "start", "bold")
        pg.txt(24, 62, self.subtitulo, 13.5, MUTE)
        pg.rect(24, 84, ancho_d, alto_d, "#ffffff", "#cbd5e1", 1, 8)
        pg.add('<g transform="translate(24 84)">' + "\n".join(h.o) + "</g>")
        y = 84
        pg.rect(col_x, y, col_w, 24 + 24 * len(tabla) + 6, "#ffffff", "#cbd5e1", 1, 8)
        pg.txt(col_x + 12, y + 20, "Pata", 12, MUTE, "start", "bold")
        pg.txt(col_x + 80, y + 20, "Qué es", 12, MUTE, "start", "bold")
        pg.txt(col_x + 80 + (col_w - 80) * 0.45, y + 20, "A dónde va", 12, MUTE, "start", "bold")
        from .hoja import MONO
        for i, (pata, color, que, adonde) in enumerate(tabla):
            yy = y + 24 + 22 + 24 * i - 6
            pg.txt(col_x + 12, yy, pata, 12.5, color, "start", "bold", MONO)
            pg.txt(col_x + 80, yy, que, 12.5, TXT)
            pg.txt(col_x + 80 + (col_w - 80) * 0.45, yy, adonde, 12.5, TXT)
        y += 24 + 24 * len(tabla) + 28
        pg.txt(col_x + 4, y, "Para armarlo", 14, "#0f172a", "start", "bold")
        y += 12
        for i, env in lineas:
            for k, t in enumerate(env):
                pg.txt(col_x + (4 if k == 0 else 20), y + 16 + 18 * k, (f"{i}. " if k == 0 else "") + t, 12.5, TXT)
            y += 18 * len(env) + 8
        y += 16
        for a in self.avisos:
            env = textwrap.wrap(a, int(col_w / 6.3))
            for k, t in enumerate(env):
                pg.txt(col_x + 4, y + 14 + 18 * k, ("⚠ " if k == 0 else "   ") + t, 12.5, "#b91c1c")
            y += 18 * len(env) + 6
        os.makedirs(salida, exist_ok=True)
        ruta = os.path.join(salida, f"{self.id}.svg")
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write(pg.svg())
        return ruta
