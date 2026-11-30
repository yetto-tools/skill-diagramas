# skill-diagramas

Una **skill de Claude Code** y una biblioteca en Python (solo biblioteca estándar) para dibujar **diagramas de montaje pictóricos** en SVG: el chip o la placa vistos desde arriba, patas rotuladas, cables de colores por función, piezas reconocibles, una tabla «pata → qué es → a dónde va» y los pasos para armarlo.

Familias con datos verificados: **PIC**, **PICAXE**, **Raspberry Pi Pico (RP2040)**, **ESP32**, **ESP8266** y **Arduino** (Nano v3 y UNO R4 Minima).

| | |
|---|---|
| ![PIC16F887: LED](ejemplos/montaje/pic16f887-led.svg) | ![Pico: LED y pulsador](ejemplos/montaje/rp2040-pico-led-pulsador.svg) |
| ![ESP32-DevKitC](ejemplos/pinout/pinout-esp32-devkitc-v4.svg) | ![NodeMCU](ejemplos/montaje/esp8266-nodemcu-led-pulsador.svg) |

> Son **diagramas de montaje, no fotografías**. Los ejemplos son propuestas: ninguno se ha armado ni medido.

## Instalar la skill (en otro equipo o sesión)
Copia la carpeta `skills/diagramas-pictoricos` a:
- `~/.claude/skills/` (disponible en todos tus proyectos), o
- `<tu-proyecto>/.claude/skills/` (solo ese proyecto).

```bash
git clone https://github.com/yetto-tools/skill-diagramas.git
cp -r skill-diagramas/skills/diagramas-pictoricos ~/.claude/skills/      # Windows: copiar a %USERPROFILE%\.claude\skills\
```
Claude Code la ofrece cuando le pidas un diagrama de conexión, un pinout o un esquema de montaje.

## Usarla sin Claude
```bash
python skills/diagramas-pictoricos/scripts/diagramas_cli.py listar
python skills/diagramas-pictoricos/scripts/diagramas_cli.py pinout todos -o ejemplos/pinout
python skills/diagramas-pictoricos/scripts/diagramas_cli.py ejemplo todos -o ejemplos/montaje
python -m unittest discover -s tests -v
```

## Qué contiene
```
skills/diagramas-pictoricos/
  SKILL.md                reglas de diseño, API, particularidades por familia y cómo añadir una placa
  datos/*.json            10 chips y placas, con fuentes y estado de verificación
  scripts/diagramas/      hoja SVG, piezas, chips DIP y placas, motor de montaje, pinouts, ejemplos
  scripts/diagramas_cli.py
herramientas/generar_datos.py   regenera datos/ con su procedencia
tests/                  datos y generación (valida el XML, las fuentes y valores comprobados a mano)
ejemplos/               pinouts y montajes de ejemplo generados
```

## Datos y su procedencia
| Placa o chip | Fuente |
|---|---|
| PIC16F887, PIC16F876A, PIC16F628A | Device Packs de [PyxPic](https://github.com/yetto-tools/PyxPic) (DS40001291H, DS39582C, DS40044G) |
| PIC12F675 | DS41190G p.4 |
| PICAXE-08M2 / 14M2 / 20M2 | diagramas oficiales de <https://picaxe.com/what-is-picaxe/picaxe-pinouts/> |
| Raspberry Pi Pico | datasheet de la Pico; funciones de GPIO por la tabla de selección de función del RP2040 |
| ESP32-DevKitC V4 | tablas J2/J3 de la [guía de usuario de Espressif](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html) |
| Arduino Nano | [pinout oficial A000005](https://docs.arduino.cc/resources/pinouts/A000005-full-pinout.pdf) |
| Arduino UNO R4 Minima | [pinout oficial ABX00080](https://docs.arduino.cc/resources/pinouts/ABX00080-full-pinout.pdf) |
| NodeMCU v1.0 | [mapa de pines oficial](https://github.com/nodemcu/nodemcu-devkit-v1.0) y la tabla D-etiqueta → GPIO de Random Nerd Tutorials |

**Sin confirmar**: si los GPIO del ESP8266 toleran 5 V (se tratan como no tolerantes); el circuito de descarga de PICAXE (no se dibuja); el UNO R4 WiFi (solo se cubre el Minima); en el Nano, I²C/interrupciones/SPI (no están en el PDF oficial).

## Añadir una placa
Ver «Añadir una placa o chip» en [`SKILL.md`](skills/diagramas-pictoricos/SKILL.md): fuente oficial, JSON en `datos/`, `validar` y una prueba con valores comprobados contra la fuente.
