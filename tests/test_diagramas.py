"""Pruebas de datos y de generacion. Solo biblioteca estandar:  python -m unittest discover -s tests -v"""
import os
import sys
import tempfile
import unittest
import xml.dom.minidom

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "skills", "diagramas-pictoricos", "scripts"))

from diagramas import datos as D  # noqa: E402
from diagramas import ejemplos, pinout  # noqa: E402
from diagramas.montaje import Montaje  # noqa: E402


class Datos(unittest.TestCase):
    def test_hay_las_doce_placas_y_son_coherentes(self):
        ids = D.catalogo()
        self.assertEqual(len(ids), 12, ids)
        for i in ids:
            self.assertEqual(D.validar(D.cargar(i)), [], i)

    def test_cada_dato_cita_su_fuente(self):
        for i in D.catalogo():
            d = D.cargar(i)
            self.assertTrue(d["fuentes"], i)
            self.assertIn(d["verificado"], ("completo", "parcial"), i)

    def test_numero_de_pines(self):
        esperado = {"pic16f887": 40, "pic16f876a": 28, "pic16f628a": 18, "pic12f675": 8, "picaxe-08m2": 8, "picaxe-14m2": 14, "picaxe-20m2": 20,
                    "rp2040-pico": 40, "esp32-devkitc-v4": 38, "esp8266-nodemcu-v1": 30, "arduino-nano-v3": 30, "arduino-uno-r4-minima": 32}
        for i, n in esperado.items():
            self.assertEqual(len(D.cargar(i)["pines"]), n, i)

    def test_los_dip_alimentan_por_pines_conocidos(self):
        # DS40001291H p.7, DS41190G p.4 y los diagramas oficiales de PICAXE
        casos = {"pic16f887": ({11, 32}, {12, 31}), "pic12f675": ({1}, {8}), "picaxe-08m2": ({1}, {8}), "picaxe-14m2": ({1}, {14}), "picaxe-20m2": ({1}, {20})}
        for i, (vdd, vss) in casos.items():
            d = D.cargar(i)
            self.assertEqual({p["n"] for p in d["pines"] if p["tipo"] == "power"}, vdd, i)
            self.assertEqual({p["n"] for p in d["pines"] if p["tipo"] == "gnd"} & vss, vss, i)

    def test_valores_verificados_a_mano_contra_la_fuente(self):
        pic = D.cargar("pic16f887")
        self.assertEqual(D.pin(pic, 19)["nombre"], "RD0")
        self.assertEqual(D.pin(pic, 25)["nombre"], "RC6")
        self.assertIn("TX", D.pin(pic, 25)["funciones"])
        p20 = D.cargar("picaxe-20m2")
        self.assertEqual(D.pin(p20, 4)["nombre"], "C.6")
        self.assertTrue(D.pin(p20, 4).get("entrada"))      # «(In) C.6»: solo entrada
        self.assertEqual(D.pin(D.cargar("picaxe-08m2"), 2)["nombre"], "C.5")
        pico = D.cargar("rp2040-pico")
        self.assertEqual(D.pin(pico, 40)["nombre"], "VBUS")
        self.assertEqual(D.pin(pico, 39)["nombre"], "VSYS")
        self.assertEqual(D.pin(pico, 36)["nombre"], "3V3(OUT)")
        self.assertEqual(D.pin(pico, 20)["nombre"], "GP15")
        self.assertIn("ADC0", D.pin(pico, "GP26")["funciones"])
        self.assertFalse(pico["tolerante_5v"])
        esp = D.cargar("esp32-devkitc-v4")
        for nombre in ("VP", "VN", "IO34", "IO35"):
            self.assertTrue(D.pin(esp, nombre).get("entrada"), nombre)
        self.assertEqual(sum(1 for p in esp["pines"] if p["lado"] == "izq"), 19)
        self.assertEqual(sum(1 for p in esp["pines"] if p["lado"] == "der"), 19)
        self.assertIn("GPIO5", D.pin(D.cargar("esp8266-nodemcu-v1"), "D1")["funciones"])
        self.assertIn("GPIO16", D.pin(D.cargar("esp8266-nodemcu-v1"), "D0")["funciones"])
        nano = D.cargar("arduino-nano-v3")                           # pinout oficial A000005
        self.assertIn("PB5", D.pin(nano, "D13")["funciones"])
        self.assertIn("PC4", D.pin(nano, "A4")["funciones"])
        self.assertIn("PD1", D.pin(nano, "D1")["funciones"])
        self.assertEqual(sum(1 for p in nano["pines"] if p["lado"] == "izq"), 15)
        uno = D.cargar("arduino-uno-r4-minima")                      # pinout oficial ABX00080
        self.assertIn("P111", D.pin(uno, "D13")["funciones"])
        self.assertIn("IIC_SDA1", D.pin(uno, "D14/SDA")["funciones"])
        self.assertIn("SCI_TXD2", D.pin(uno, "D1/TX")["funciones"])
        self.assertEqual(sum(1 for p in uno["pines"] if p["lado"] == "izq"), 14)
        self.assertEqual(sum(1 for p in uno["pines"] if p["lado"] == "der"), 18)

    def test_posicion_dip(self):
        d = D.cargar("pic16f887")
        self.assertEqual(D.posicion(d, D.pin(d, 1)), ("izq", 0))
        self.assertEqual(D.posicion(d, D.pin(d, 20)), ("izq", 19))
        self.assertEqual(D.posicion(d, D.pin(d, 21)), ("der", 19))   # abajo a la derecha
        self.assertEqual(D.posicion(d, D.pin(d, 40)), ("der", 0))    # arriba a la derecha


class Generacion(unittest.TestCase):
    def _xml(self, ruta):
        doc = xml.dom.minidom.parse(ruta)                             # SVG bien formado
        self.assertTrue(doc.getElementsByTagName("title"))           # accesibilidad
        self.assertTrue(doc.getElementsByTagName("desc"))
        return " ".join(" ".join(n.firstChild.data.split()) for n in doc.getElementsByTagName("text") if n.firstChild)

    def test_pinouts(self):
        with tempfile.TemporaryDirectory() as t:
            for i in D.catalogo():
                self._xml(pinout.pinout(D.cargar(i), t))

    def test_ejemplos_de_montaje(self):
        with tempfile.TemporaryDirectory() as t:
            rutas = ejemplos.generar("todos", t)
            self.assertEqual(len(rutas), 8)
            for r in rutas:
                texto = self._xml(r)
                self.assertIn("sin armar ni medir", texto)           # honestidad: son propuestas

    def _i2c(self, nombre, carpeta, valor="4k7"):
        m = Montaje("i2c", D.cargar("pic16f887"), "I2C", "prueba")
        m.i2c(18, 23, nombre, "0x3C", valor)
        return m.guardar(carpeta)

    def test_i2c_oled_y_pcf8574(self):
        with tempfile.TemporaryDirectory() as t:
            oled = self._xml(self._i2c("OLED SSD1306", t))
            self.assertIn("GND VCC SCL SDA", oled)                    # cabecera del modulo, en ese orden
            self.assertNotIn("P0-P7", oled)
            self.assertIn("P0-P7", self._xml(self._i2c("PCF8574", t)))

    def test_rotulos_encima_de_los_cables_y_tabla_dentro_de_la_pagina(self):
        with tempfile.TemporaryDirectory() as t:
            ruta = self._i2c("Sensor con un nombre bastante largo", t)
            with open(ruta, encoding="utf-8") as f:
                svg = f.read()
            panel = svg[svg.index("<g transform"):svg.index("</g>\n<rect")]
            self.assertGreater(panel.index(">4,7 kΩ<"), panel.rindex("<polyline"))
            self.assertGreater(panel.index('fill="#e8d5a8"'), panel.rindex("<polyline"))   # cuerpo de la resistencia
            ancho = int(xml.dom.minidom.parse(ruta).documentElement.getAttribute("width"))
            for n in xml.dom.minidom.parse(ruta).getElementsByTagName("text"):
                if n.firstChild.data.startswith("SCL del"):
                    self.assertLess(float(n.getAttribute("x")) + 6 * len(n.firstChild.data), ancho)


if __name__ == "__main__":
    unittest.main()
