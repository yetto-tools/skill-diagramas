#!/usr/bin/env python3
"""Genera skills/diagramas-pictoricos/datos/*.json: un archivo por chip o placa, con la procedencia de cada dato.

    python herramientas/generar_datos.py --pyxpic RUTA/A/PyxPic/devices

Solo hace falta --pyxpic (o la variable PYXPIC_DEVICES) para regenerar los PIC con Device Pack; los JSON ya estan en datos/ y se pueden editar a mano.

Procedencia (todo verificado el 2026-11-30 salvo lo marcado):
  * PIC16F887, PIC16F876A, PIC16F628A: Device Packs de PyxPic (devices/*/pins.json), que citan DS40001291H, DS39582C y DS40044G.
  * PIC12F675: hoja de datos DS41190G p.4 (leida a mano; no tiene Device Pack).
  * PICAXE-08M2, 14M2 y 20M2: diagramas oficiales https://picaxe.com/what-is-picaxe/picaxe-pinouts/ (pinout08m2.jpg, pinout14m2.jpg, pinout20m2.jpg).
  * Raspberry Pi Pico (RP2040): datasheet de Raspberry Pi; funciones de GPIO generadas con las reglas de la tabla de seleccion de funcion.
  * ESP32-DevKitC V4: tabla de cabeceras J2/J3 de https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html
  * NodeMCU v1.0 (ESP-12E): mapa de pines oficial https://github.com/nodemcu/nodemcu-devkit-v1.0 (Documents/NODEMCU_DEVKIT_V1.0_PINMAP.png)
    y mapa D-etiqueta -> GPIO de https://randomnerdtutorials.com/esp8266-pinout-reference-gpios/
"""
import argparse
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.abspath(os.path.join(AQUI, "..", "skills", "diagramas-pictoricos", "datos"))


def guardar(d):
    os.makedirs(DATOS, exist_ok=True)
    ruta = os.path.join(DATOS, d["id"] + ".json")
    open(ruta, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print(os.path.relpath(ruta, os.path.join(AQUI, "..")), len(d["pines"]), "pines")


def pin(n, nombre, funciones=(), tipo="gpio", entrada=False, lado=None, fila=None):
    p = {"n": n, "nombre": nombre, "funciones": list(funciones), "tipo": tipo}
    if entrada:
        p["entrada"] = True
    if lado:
        p["lado"], p["fila"] = lado, fila
    return p


# ---------------------------------------------------------------------------------------------- PIC (Device Packs de PyxPic y DS41190G)
def tipo_pic(p):
    nombre = p["name"]
    if p.get("power"):
        return "gnd" if nombre.startswith("VSS") else "power"
    if "MCLR" in p.get("functions", []) or nombre == "MCLR":
        return "reset"
    if nombre.startswith("OSC"):
        return "especial"
    return "gpio"


def pic_desde_pyxpic(raiz, carpeta, id_, nombre, alim, fuente):
    j = json.load(open(os.path.join(raiz, carpeta, "pins.json"), encoding="utf-8"))
    pk = j["packages"][0]
    pines = [pin(p["number"], p["name"], p.get("functions", []), tipo_pic(p), p.get("input_only", False)) for p in pk["pins"]]
    guardar(dict(id=id_, nombre=nombre, familia="pic", tipo="dip", paquete=pk["name"], alimentacion=alim, logica="la de VDD", tolerante_5v=None,
                 pines=pines, notas=[], advertencias=[], fuentes=[fuente, "Device Pack de PyxPic: devices/%s/pins.json (%s)" % (carpeta, pk["source"])], verificado="completo"))


def pic12f675():
    f = {1: ("VDD", [], "power"), 2: ("GP5", ["T1CKI", "OSC1", "CLKIN"], "gpio"), 3: ("GP4", ["AN3", "T1G", "OSC2", "CLKOUT"], "gpio"), 4: ("GP3", ["MCLR", "VPP"], "reset"),
         5: ("GP2", ["AN2", "T0CKI", "INT", "COUT"], "gpio"), 6: ("GP1", ["AN1", "CIN-", "VREF", "ICSPCLK"], "gpio"), 7: ("GP0", ["AN0", "CIN+", "ICSPDAT"], "gpio"), 8: ("VSS", [], "gnd")}
    pines = [pin(n, nm, fu, t, entrada=(n == 4)) for n, (nm, fu, t) in f.items()]
    guardar(dict(id="pic12f675", nombre="PIC12F675", familia="pic", tipo="dip", paquete="PDIP8", alimentacion="2,0 a 5,5 V", logica="la de VDD", tolerante_5v=None, pines=pines,
                 notas=["GP3 es solo entrada (MCLR si MCLRE está activado).", "Los pines arrancan como analógicos: ANSEL = 0 para usarlos como digitales."], advertencias=[],
                 fuentes=["DS41190G p.4 (PIC12F629/675), diagrama de pines 8-pin PDIP"], verificado="completo"))


# ---------------------------------------------------------------------------------------------- PICAXE (diagramas oficiales)
def picaxe(id_, nombre, paquete, filas, notas, vmax=None):
    tipos = {"+V": "power", "0V": "gnd"}
    pines = []
    for n, (nombre_pin, funciones, entrada) in filas.items():
        pines.append(pin(n, nombre_pin, funciones, tipos.get(nombre_pin, "gpio"), entrada))
    guardar(dict(id=id_, nombre=nombre, familia="picaxe", tipo="dip", paquete=paquete, alimentacion="3 V, 4,5 V o 5 V (según picaxe.com)", logica="la de +V", tolerante_5v=None, pines=pines,
                 notas=notas, advertencias=["La pata de descarga «Serial In» y la de «Serial Out» se usan para programar con el cable: consulta el circuito de descarga en el manual 1 de PICAXE (no se dibuja aquí)."],
                 fuentes=["https://picaxe.com/what-is-picaxe/picaxe-pinouts/ (diagrama oficial %s)" % id_.replace("picaxe-", "pinout"), "https://www.picaxe.com/docs/picaxe_manual1.pdf"], verificado="completo"))


def todos_picaxe():
    picaxe("picaxe-08m2", "PICAXE-08M2", "DIL8", {
        1: ("+V", [], False), 2: ("C.5", ["Serial In", "In"], True), 3: ("C.4", ["Touch", "ADC", "Out", "In"], False), 4: ("C.3", ["In"], True),
        5: ("C.2", ["In", "Out", "ADC", "Touch", "pwm", "tune", "SRQ", "hi2c sda"], False), 6: ("C.1", ["In", "Out", "ADC", "Touch", "hserin", "SRI", "hi2c scl"], False),
        7: ("C.0", ["Serial Out", "Out", "hserout", "DAC"], False), 8: ("0V", [], False)},
        ["C.5 y C.3 son solo entrada en el diagrama oficial.", "Hasta 6 entradas/salidas, 3 con ADC/táctil."])
    picaxe("picaxe-14m2", "PICAXE-14M2", "DIL14", {
        1: ("+V", [], False), 2: ("C.5", ["Serial In", "In"], True), 3: ("C.4", ["Touch", "ADC", "Out", "In"], False), 4: ("C.3", ["In"], True),
        5: ("C.2", ["kb clk", "hpwm A", "pwm", "Out", "In"], False), 6: ("C.1", ["kb data", "hpwm B", "Out", "In"], False), 7: ("C.0", ["hpwm C", "pwm", "Touch", "ADC", "Out", "In"], False),
        8: ("B.5", ["In", "Out", "ADC", "Touch", "hpwm D"], False), 9: ("B.4", ["In", "Out", "ADC", "Touch", "pwm", "hi2c sda"], False), 10: ("B.3", ["In", "Out", "ADC", "Touch", "hi2c scl"], False),
        11: ("B.2", ["In", "Out", "ADC", "Touch", "pwm", "SRQ"], False), 12: ("B.1", ["In", "Out", "ADC", "Touch", "SRI", "hserin"], False), 13: ("B.0", ["Serial Out", "Out", "hserout", "DAC"], False),
        14: ("0V", [], False)},
        ["C.5 y C.3 son solo entrada en el diagrama oficial.", "Hasta 12 entradas/salidas, 7 con ADC/táctil."])
    picaxe("picaxe-20m2", "PICAXE-20M2", "DIL20", {
        1: ("+V", [], False), 2: ("Serial In", [], True), 3: ("C.7", ["Touch", "ADC", "Out", "In"], False), 4: ("C.6", ["In"], True),
        5: ("C.5", ["hpwm A", "pwm", "Out", "In"], False), 6: ("C.4", ["hpwm B", "Out", "In"], False), 7: ("C.3", ["hpwm C", "pwm", "Touch", "ADC", "Out", "In"], False),
        8: ("C.2", ["kb clk", "pwm", "Touch", "ADC", "Out", "In"], False), 9: ("C.1", ["kb data", "Touch", "ADC", "Out", "In"], False), 10: ("C.0", ["hserout", "Out", "In"], False),
        11: ("B.7", ["In", "Out", "hi2c scl"], False), 12: ("B.6", ["In", "Out", "ADC", "Touch", "hserin"], False), 13: ("B.5", ["In", "Out", "ADC", "Touch", "hi2c sda"], False),
        14: ("B.4", ["In", "Out", "ADC", "Touch", "hpwm D"], False), 15: ("B.3", ["In", "Out", "ADC", "Touch"], False), 16: ("B.2", ["In", "Out", "ADC", "Touch"], False),
        17: ("B.1", ["In", "Out", "ADC", "Touch", "SRQ", "pwm"], False), 18: ("B.0", ["In", "Out", "ADC", "Touch", "SRI"], False), 19: ("Serial Out", ["DAC"], False), 20: ("0V", [], False)},
        ["C.6 es solo entrada (limitación del silicio, según picaxe.com).", "Hasta 18 entradas/salidas, 11 con ADC/táctil."])


# ---------------------------------------------------------------------------------------------- Raspberry Pi Pico (RP2040)
def funciones_rp2040(n):
    spi = ["RX", "CSn", "SCK", "TX"][n % 4]
    f = [f"SPI{(n // 8) % 2} {spi}", f"UART{((n + 4) // 8) % 2} " + ["TX", "RX", "CTS", "RTS"][n % 4],
         f"I2C{(n // 2) % 2} " + ("SDA" if n % 2 == 0 else "SCL"), f"PWM{(n // 2) % 8}" + ("A" if n % 2 == 0 else "B")]
    if n in (26, 27, 28):
        f.insert(0, f"ADC{n - 26}")
    return f


def pico():
    izq = [("GP0", 0), ("GP1", 1), ("GND", None), ("GP2", 2), ("GP3", 3), ("GP4", 4), ("GP5", 5), ("GND", None), ("GP6", 6), ("GP7", 7), ("GP8", 8), ("GP9", 9), ("GND", None),
           ("GP10", 10), ("GP11", 11), ("GP12", 12), ("GP13", 13), ("GND", None), ("GP14", 14), ("GP15", 15)]
    der = [("GP16", 16), ("GP17", 17), ("GND", None), ("GP18", 18), ("GP19", 19), ("GP20", 20), ("GP21", 21), ("GND", None), ("GP22", 22), ("RUN", "run"), ("GP26", 26), ("GP27", 27),
           ("AGND", "agnd"), ("GP28", 28), ("ADC_VREF", "vref"), ("3V3(OUT)", "3v3"), ("3V3_EN", "en"), ("GND", None), ("VSYS", "vsys"), ("VBUS", "vbus")]
    pines = []
    for lado, lista, base in (("izq", izq, 1), ("der", der, 21)):
        # derecha: el pin 21 esta abajo y el 40 arriba
        ordenada = list(enumerate(lista))
        for i, (nombre, g) in ordenada:
            n = base + i
            fila = i if lado == "izq" else 19 - i
            if isinstance(g, int):
                pines.append(pin(n, nombre, funciones_rp2040(g), "gpio", lado=lado, fila=fila))
            elif g is None or g == "agnd":
                pines.append(pin(n, nombre, ["tierra analógica"] if g == "agnd" else [], "gnd", lado=lado, fila=fila))
            elif g == "run":
                pines.append(pin(n, nombre, ["habilita el RP2040; pull-up interno de ~50 kΩ"], "reset", lado=lado, fila=fila))
            elif g == "en":
                pines.append(pin(n, nombre, ["a GND apaga la placa"], "reset", lado=lado, fila=fila))
            elif g == "3v3":
                pines.append(pin(n, nombre, ["salida regulada, máx. ~300 mA"], "power", lado=lado, fila=fila))
            elif g == "vsys":
                pines.append(pin(n, nombre, ["entrada de sistema"], "power", lado=lado, fila=fila))
            elif g == "vbus":
                pines.append(pin(n, nombre, ["5 V del USB"], "power", lado=lado, fila=fila))
            else:
                pines.append(pin(n, nombre, ["referencia del ADC"], "especial", lado=lado, fila=fila))
    guardar(dict(id="rp2040-pico", nombre="Raspberry Pi Pico", familia="rp2040", tipo="modulo", paquete="Pico (40 pines, USB arriba)", alimentacion="USB 5 V (VBUS) o VSYS", logica="3,3 V",
                 tolerante_5v=False, numerar=True, dibujo={"estilo": "pico", "usb": "arriba"}, pines=pines,
                 notas=["GP25 maneja el LED de la placa (no sale a la cabecera).", "GP26 a GP28 son entradas ADC; GP29 mide VSYS."],
                 advertencias=["Los GPIO son de 3,3 V y NO toleran 5 V: usa un convertidor de nivel con señales de 5 V."],
                 fuentes=["https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf (pinout y pines 30, 33, 35-40)", "Datasheet RP2040, tabla de selección de función (SPI/UART/I2C/PWM generadas por regla)"], verificado="completo"))


# ---------------------------------------------------------------------------------------------- ESP32-DevKitC V4
def esp32():
    j2 = [("3V3", "power", ["3,3 V"]), ("EN", "reset", ["CHIP_PU", "reset"]), ("VP", "gpio", ["GPIO36", "ADC1_CH0", "S_VP"]), ("VN", "gpio", ["GPIO39", "ADC1_CH3", "S_VN"]),
          ("IO34", "gpio", ["GPIO34", "ADC1_CH6", "VDET_1"]), ("IO35", "gpio", ["GPIO35", "ADC1_CH7", "VDET_2"]), ("IO32", "gpio", ["GPIO32", "ADC1_CH4", "TOUCH_CH9", "XTAL_32K_P"]),
          ("IO33", "gpio", ["GPIO33", "ADC1_CH5", "TOUCH_CH8", "XTAL_32K_N"]), ("IO25", "gpio", ["GPIO25", "ADC2_CH8", "DAC_1"]), ("IO26", "gpio", ["GPIO26", "ADC2_CH9", "DAC_2"]),
          ("IO27", "gpio", ["GPIO27", "ADC2_CH7", "TOUCH_CH7"]), ("IO14", "gpio", ["GPIO14", "ADC2_CH6", "TOUCH_CH6", "MTMS"]), ("IO12", "gpio", ["GPIO12", "ADC2_CH5", "TOUCH_CH5", "MTDI"]),
          ("GND", "gnd", []), ("IO13", "gpio", ["GPIO13", "ADC2_CH4", "TOUCH_CH4", "MTCK"]), ("D2", "flash", ["GPIO9", "flash SPI"]), ("D3", "flash", ["GPIO10", "flash SPI"]),
          ("CMD", "flash", ["GPIO11", "flash SPI"]), ("5V", "power", ["5 V"])]
    j3 = [("GND", "gnd", []), ("IO23", "gpio", ["GPIO23"]), ("IO22", "gpio", ["GPIO22"]), ("TX", "gpio", ["GPIO1", "U0TXD"]), ("RX", "gpio", ["GPIO3", "U0RXD"]), ("IO21", "gpio", ["GPIO21"]),
          ("GND", "gnd", []), ("IO19", "gpio", ["GPIO19"]), ("IO18", "gpio", ["GPIO18"]), ("IO5", "gpio", ["GPIO5"]), ("IO17", "gpio", ["GPIO17", "solo WROOM/SOLO-1"]),
          ("IO16", "gpio", ["GPIO16", "solo WROOM/SOLO-1"]), ("IO4", "gpio", ["GPIO4", "ADC2_CH0", "TOUCH_CH0"]), ("IO0", "gpio", ["GPIO0", "ADC2_CH1", "TOUCH_CH1", "Boot"]),
          ("IO2", "gpio", ["GPIO2", "ADC2_CH2", "TOUCH_CH2"]), ("IO15", "gpio", ["GPIO15", "ADC2_CH3", "TOUCH_CH3", "MTDO"]), ("D1", "flash", ["GPIO8", "flash SPI"]),
          ("D0", "flash", ["GPIO7", "flash SPI"]), ("CLK", "flash", ["GPIO6", "flash SPI"])]
    pines = []
    solo_entrada = {"VP", "VN", "IO34", "IO35"}
    for i, (nombre, tipo, fu) in enumerate(j2):
        pines.append(pin(i + 1, nombre, fu, tipo, nombre in solo_entrada, "izq", i))
    for i, (nombre, tipo, fu) in enumerate(j3):
        pines.append(pin(20 + i, nombre, fu, tipo, False, "der", i))
    guardar(dict(id="esp32-devkitc-v4", nombre="ESP32-DevKitC V4", familia="esp32", tipo="modulo", paquete="DevKitC V4 (38 pines, USB arriba)", alimentacion="USB 5 V o pin 5V; 3V3 regulado", logica="3,3 V",
                 tolerante_5v=False, dibujo={"estilo": "esp32-devkitc", "usb": "arriba", "giro180": True}, pines=pines,
                 notas=["El dibujo gira la placa 180° respecto a la guía de Espressif (USB arriba, como en las fotos): la cabecera J2 (3V3, EN, VP…) queda a la derecha y J3 (GND, IO23…) a la izquierda. Los números de pin de los datos son J2 = 1 a 19 y J3 = 20 a 38.",
                        "VP, VN, IO34 e IO35 son solo entrada.", "IO0 es el pin de arranque (Boot): a GND al reiniciar entra en modo de descarga."],
                 advertencias=["D0, D1, D2, D3, CMD y CLK (GPIO6 a GPIO11) comunican con la flash SPI: no los uses.", "Los GPIO son de 3,3 V y no toleran 5 V.",
                               "GPIO16 y GPIO17 solo están libres con los módulos WROOM y SOLO-1 (en WROVER van a la PSRAM)."],
                 fuentes=["https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html (tablas J2 y J3)"], verificado="completo"))


# ---------------------------------------------------------------------------------------------- NodeMCU v1.0 (ESP-12E)
def nodemcu():
    izq = [("A0", "especial", ["ADC0", "TOUT", "0 a 3,3 V (divisor 220k/100k)"]), ("RSV", "nc", ["reservado"]), ("RSV", "nc", ["reservado"]), ("SD3", "flash", ["GPIO10", "SDD3"]),
           ("SD2", "flash", ["GPIO9", "SDD2"]), ("SD1", "flash", ["MOSI", "SDD1"]), ("CMD", "flash", ["CS", "SDCMD"]), ("SD0", "flash", ["MISO", "SDD0"]), ("CLK", "flash", ["SCLK", "SDCLK"]),
           ("GND", "gnd", []), ("3V3", "power", ["3,3 V"]), ("EN", "reset", ["habilita el chip"]), ("RST", "reset", ["reset"]), ("GND", "gnd", []), ("VIN", "power", ["5 V del USB"])]
    der = [("D0", "gpio", ["GPIO16", "USER (LED)", "WAKE", "sin interrupción ni PWM/I2C"]), ("D1", "gpio", ["GPIO5", "SCL habitual"]), ("D2", "gpio", ["GPIO4", "SDA habitual"]),
           ("D3", "gpio", ["GPIO0", "FLASH", "arranque"]), ("D4", "gpio", ["GPIO2", "TXD1", "arranque"]), ("3V3", "power", ["3,3 V"]), ("GND", "gnd", []),
           ("D5", "gpio", ["GPIO14", "HSCLK"]), ("D6", "gpio", ["GPIO12", "HMISO"]), ("D7", "gpio", ["GPIO13", "RXD2", "HMOSI"]), ("D8", "gpio", ["GPIO15", "TXD2", "HCS", "arranque"]),
           ("D9", "gpio", ["GPIO3", "RXD0"]), ("D10", "gpio", ["GPIO1", "TXD0"]), ("GND", "gnd", []), ("3V3", "power", ["3,3 V"])]
    pines = []
    for i, (nombre, tipo, fu) in enumerate(izq):
        pines.append(pin(i + 1, nombre, fu, tipo, False, "izq", i))
    for i, (nombre, tipo, fu) in enumerate(der):
        pines.append(pin(16 + i, nombre, fu, tipo, False, "der", i))
    guardar(dict(id="esp8266-nodemcu-v1", nombre="NodeMCU v1.0 (ESP8266)", familia="esp8266", tipo="modulo", paquete="NodeMCU v1.0 ESP-12E (30 pines, USB arriba)", alimentacion="USB 5 V o VIN; 3V3 regulado",
                 logica="3,3 V", tolerante_5v=False, dibujo={"estilo": "nodemcu", "usb": "arriba", "giro180": True}, pines=pines,
                 notas=["El dibujo gira la placa 180° respecto al mapa oficial (USB arriba, como en las fotos): la cabecera con A0/RSV/SD3… queda a la derecha y la de D0…D10 a la izquierda.",
                        "GPIO0 (D3), GPIO2 (D4) y GPIO15 (D8) fijan el modo de arranque: GPIO0 a GND = descarga; GPIO2 debe estar en alto; GPIO15 debe estar en bajo.",
                        "El LED azul de usuario del NodeMCU está en D0 (GPIO16) según el mapa oficial; el módulo ESP-12E suele llevar otro en GPIO2."],
                 advertencias=["Los GPIO son de 3,3 V. No se confirmó en las fuentes leídas si toleran 5 V: trátalos como NO tolerantes (máx. 3,6 V).",
                               "A0 admite 0 a 3,3 V en esta placa gracias a su divisor interno (el chip solo admite 0 a 1 V).",
                               "SD0 a SD3, CMD y CLK son de la flash: no los uses."],
                 fuentes=["https://github.com/nodemcu/nodemcu-devkit-v1.0 (Documents/NODEMCU_DEVKIT_V1.0_PINMAP.png)", "https://randomnerdtutorials.com/esp8266-pinout-reference-gpios/ (D-etiqueta -> GPIO, pines de arranque)"],
                 verificado="completo"))


# ---------------------------------------------------------------------------------------------- Arduino Nano (ATmega328P) y UNO R4 Minima
def arduino_nano():
    """Pinout oficial A000005: https://docs.arduino.cc/resources/pinouts/A000005-full-pinout.pdf (USB arriba; puertos del ATmega328P)."""
    izq = [("D13", "gpio", ["PB5", "LED_BUILTIN"]), ("3V3", "power", ["+3V3, máx. 50 mA"]), ("AREF", "especial", ["referencia analógica"]), ("A0", "especial", ["PC0", "D14", "ADC0"]),
           ("A1", "especial", ["PC1", "D15", "ADC1"]), ("A2", "especial", ["PC2", "D16", "ADC2"]), ("A3", "especial", ["PC3", "D17", "ADC3"]), ("A4", "especial", ["PC4", "D18", "ADC4"]),
           ("A5", "especial", ["PC5", "D19", "ADC5"]), ("A6", "especial", ["ADC6", "solo analógico"]), ("A7", "especial", ["ADC7", "solo analógico"]), ("5V", "power", ["+5V"]),
           ("RESET", "reset", ["PC6"]), ("GND", "gnd", []), ("VIN", "power", ["entrada de 7 a 12 V"])]
    der = [("D12", "gpio", ["PB4", "CIPO"]), ("D11", "gpio", ["PB3", "COPI", "PWM"]), ("D10", "gpio", ["PB2", "PWM"]), ("D9", "gpio", ["PB1", "PWM"]), ("D8", "gpio", ["PB0"]),
           ("D7", "gpio", ["PD7"]), ("D6", "gpio", ["PD6", "PWM"]), ("D5", "gpio", ["PD5", "PWM"]), ("D4", "gpio", ["PD4"]), ("D3", "gpio", ["PD3", "PWM"]), ("D2", "gpio", ["PD2"]),
           ("GND", "gnd", []), ("RESET", "reset", ["PC6"]), ("D0", "gpio", ["PD0", "RX"]), ("D1", "gpio", ["PD1", "TX"])]
    pines = [pin(i + 1, nm, fu, t, False, "izq", i) for i, (nm, t, fu) in enumerate(izq)] + [pin(16 + i, nm, fu, t, False, "der", i) for i, (nm, t, fu) in enumerate(der)]
    guardar(dict(id="arduino-nano-v3", nombre="Arduino Nano (v3, ATmega328P)", familia="arduino", tipo="modulo", paquete="Nano (30 pines, USB mini-B arriba)", alimentacion="USB o VIN de 7 a 12 V",
                 logica="5 V", tolerante_5v=True, dibujo={"estilo": "nano", "usb": "arriba"}, pines=pines,
                 notas=["LED_BUILTIN es D13 (PB5). Además hay LED de TX, RX y de alimentación.", "Numeración de los datos: columna izquierda 1 a 15 y derecha 16 a 30, de arriba abajo con el USB arriba.",
                        "Según el ATmega328P (no figura en el PDF oficial): A4 y A5 son SDA y SCL (I²C), D2 y D3 admiten interrupción externa, D13/D12/D11/D10 son SCK/MISO/MOSI/SS."],
                 advertencias=["Máximo 20 mA por pin de E/S y 50 mA en el pin 3V3 (PDF oficial).", "Las salidas son de 5 V: no las conectes directamente a entradas de 3,3 V.",
                               "A6 y A7 son solo entradas analógicas (no son E/S digitales)."],
                 fuentes=["https://docs.arduino.cc/resources/pinouts/A000005-full-pinout.pdf (pinout oficial; VIN 7-12 V, 20 mA por pin)", "https://docs.arduino.cc/hardware/nano/ (conector mini-B, 45 x 18 mm)"],
                 verificado="parcial"))


def arduino_uno_r4():
    """Pinout oficial ABX00080: https://docs.arduino.cc/resources/pinouts/ABX00080-full-pinout.pdf (vista superior; cabeceras con hueco entre grupos)."""
    der = [(0, "D15/SCL", "gpio", ["P100", "IIC_SCL1", "A5"]), (1, "D14/SDA", "gpio", ["P101", "IIC_SDA1", "A4"]), (2, "AREF", "especial", ["referencia analógica"]), (3, "GND", "gnd", []),
           (4, "D13", "gpio", ["P111", "RSPCKB", "LED_BUILTIN"]), (5, "D12", "gpio", ["P110", "CIPOB"]), (6, "D11", "gpio", ["P109", "COPIB", "PWM"]), (7, "D10", "gpio", ["P112", "SSLB0", "PWM"]),
           (8, "D9", "gpio", ["P303", "PWM"]), (9, "D8", "gpio", ["P304"]),
           (11, "D7", "gpio", ["P107"]), (12, "D6", "gpio", ["P106", "PWM"]), (13, "D5", "gpio", ["P102", "PWM"]), (14, "D4", "gpio", ["P103"]), (15, "D3", "gpio", ["P104", "PWM"]),
           (16, "D2", "gpio", ["P105"]), (17, "D1/TX", "gpio", ["P302", "SCI_TXD2"]), (18, "D0/RX", "gpio", ["P301", "SCI_RXD2"])]
    izq = [(4, "BOOT", "especial", ["arranque"]), (5, "IOREF", "especial", ["referencia de E/S (5 V)"]), (6, "RESET", "reset", []), (7, "3V3", "power", ["salida de 3,3 V"]),
           (8, "5V", "power", ["salida de 5 V"]), (9, "GND", "gnd", []), (10, "GND", "gnd", []), (11, "VIN", "power", ["entrada de 6 a 24 V"]),
           (13, "A0", "especial", ["P014", "AN009"]), (14, "A1", "especial", ["P000", "AN000"]), (15, "A2", "especial", ["P001", "AN001"]), (16, "A3", "especial", ["P002", "AN002"]),
           (17, "A4", "especial", ["P101", "AN021", "= D14/SDA"]), (18, "A5", "especial", ["P100", "AN022", "= D15/SCL"])]
    pines = [pin(i + 1, nm, fu, t, False, "izq", fila) for i, (fila, nm, t, fu) in enumerate(izq)]
    pines += [pin(len(izq) + 1 + i, nm, fu, t, False, "der", fila) for i, (fila, nm, t, fu) in enumerate(der)]
    guardar(dict(id="arduino-uno-r4-minima", nombre="Arduino UNO R4 Minima", familia="arduino", tipo="modulo", paquete="UNO R4 Minima (vista superior, USB-C y jack arriba)", alimentacion="USB-C o VIN de 6 a 24 V",
                 logica="5 V", tolerante_5v=True, dibujo={"estilo": "uno-r4", "usb": "arriba"}, pines=pines,
                 notas=["La cabecera izquierda es la de potencia y analógica (BOOT…VIN, A0 a A5) y la derecha la digital (D15/SCL… D0/RX), como en el pinout oficial.",
                        "A4 y A5 son los mismos pines que D14/SDA y D15/SCL: solo un periférico a la vez.", "LED_BUILTIN es D13 (P111); hay también LED de TX (P012) y RX (P013).",
                        "Numeración de los datos: izquierda 1 a 14 y derecha 15 a 32, de arriba abajo."],
                 advertencias=["Placa de 5 V (documentación oficial).", "Máximo 8 mA por pin y 60 mA en total (PDF oficial): para un LED usa una resistencia de al menos 330 Ω.",
                               "Solo se cubre el UNO R4 Minima: el UNO R4 WiFi (con ESP32-S3) no se verificó y puede diferir."],
                 fuentes=["https://docs.arduino.cc/resources/pinouts/ABX00080-full-pinout.pdf (pinout oficial, vista superior)", "https://docs.arduino.cc/hardware/uno-r4-minima/ (5 V, USB-C, RA4M1)"],
                 verificado="completo"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pyxpic", default=os.environ.get("PYXPIC_DEVICES"), help="carpeta devices/ de PyxPic (o variable PYXPIC_DEVICES)")
    a = ap.parse_args()
    if not a.pyxpic:
        ap.error("indica --pyxpic RUTA/A/PyxPic/devices (o la variable PYXPIC_DEVICES)")
    pic_desde_pyxpic(a.pyxpic, "pic16f887", "pic16f887", "PIC16F887", "2,0 a 5,5 V", "DS40001291H p.7")
    pic_desde_pyxpic(a.pyxpic, "pic16f876a", "pic16f876a", "PIC16F876A", "2,0 a 5,5 V", "DS39582C p.2")
    pic_desde_pyxpic(a.pyxpic, "pic16f628a", "pic16f628a", "PIC16F628A", "3,0 a 5,5 V", "DS40044G p.4")
    pic12f675()
    todos_picaxe()
    pico()
    esp32()
    nodemcu()
    arduino_nano()
    arduino_uno_r4()


if __name__ == "__main__":
    main()
