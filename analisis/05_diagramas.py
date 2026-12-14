"""Diagramas del Capítulo 3 (Figuras 3.1 a 3.3: metodología, arquitectura y diagrama de flujo del nodo sensor).

Uso:  python analisis/05_diagramas.py      (requiere Graphviz: comando dot)"""
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

FIG = Path(__file__).resolve().parent / "figuras"
AZUL, NARANJA, GRIS = "#1f6fae", "#d9663f", "#7a7a7a"
TINTA, TINTA2 = "#222222", "#555555"
RELLENO, RELLENO_ALERTA, RELLENO_GRIS = "#e6eef6", "#f8e3db", "#f2f2f2"

COMUN = f"""
  graph [fontname="Carlito", fontsize=13, bgcolor="white", pad=0.15];
  node  [fontname="Carlito", fontsize=13, shape=box, style="rounded,filled", fillcolor="{RELLENO}",
         color="{AZUL}", penwidth=1.2, fontcolor="{TINTA}", margin="0.14,0.08"];
  edge  [fontname="Carlito", fontsize=12, color="{TINTA2}", fontcolor="{TINTA}", penwidth=1.1, arrowsize=0.8];
"""

FLUJO = COMUN + f"""
  rankdir=TB; nodesep=0.22; ranksep=0.2; splines=ortho;
  node [fontsize=13, margin="0.08,0.05"];
  ini   [label="Inicio de ciclo (cada 1,5 s)", fillcolor="white"];
  lee   [label="Lectura con calefactor\\na 320 °C durante 150 ms"];
  ema   [label="Actualizar EMA y\\nbúferes de 10 valores"];
  buf   [label="¿Búferes\\nllenos?", shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
  car   [label=<Calcular características<br/>y distancia D<sub>M</sub>>];
  est   [label="¿t < 15 min?", shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
  cero  [label="B ← 0", fillcolor="{RELLENO_GRIS}", color="{GRIS}"];
  ano   [label=<¿D<sub>M</sub> &gt; τ y<br/>Δ% &lt; 0?>, shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
  sube  [label="B ← B + 1,5"];
  baja  [label="B ← máx(0, B − 0,2)"];
  ala   [label="¿B ≥ 25?", shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
  tx    [label="Transmitir\\nalerta LoRa", fillcolor="{RELLENO_ALERTA}", color="{NARANJA}"];
  oled  [label="Actualizar pantalla", fillcolor="{RELLENO_GRIS}", color="{GRIS}"];
  som   [label="Lectura en sombra a 200 °C\\nhasta completar el ciclo"];
  ini -> lee -> ema -> buf;
  buf -> car [xlabel="Sí "];
  buf -> som [xlabel="No "];
  car -> est;
  est -> cero [xlabel="Sí"];
  est -> ano [xlabel="No "];
  ano -> sube [xlabel="Sí "];
  ano -> baja [xlabel="No"];
  sube -> ala; baja -> ala;
  ala -> tx [xlabel="Sí"];
  ala -> oled [xlabel="No "];
  tx -> oled; cero -> oled;
  oled -> som;
  som -> ini [constraint=false, style=dashed];
  {{ rank=same; est; cero; }}
  {{ rank=same; sube; baja; }}
  {{ rank=same; ala; tx; }}
"""


def dot(fuente, nombre):
    subprocess.run(["dot", "-Tpng", "-Gdpi=300", "-o", str(FIG / nombre)], input=f"digraph G {{{fuente}}}".encode(),
                   check=True)


def _fuente():
    for f in fm.findSystemFonts():
        if "Carlito" in f:
            fm.fontManager.addfont(f)
    plt.rcParams.update({"font.family": ["Carlito", "DejaVu Sans"], "font.size": 9.5})


def _caja(ax, x, y, w, h, titulo, texto="", fc=RELLENO, ec=AZUL, ls="-", tam=9, alto_titulo=None):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=fc, ec=ec,
                                lw=1.1, ls=ls))
    if texto:
        ax.text(x + w / 2, y + h - (alto_titulo or 0.2), titulo, ha="center", va="center", fontsize=tam,
                fontweight="bold", color=TINTA)
        ax.text(x + w / 2, y + (h - (alto_titulo or 0.2) * 2) / 2 + 0.02, texto, ha="center", va="center",
                fontsize=tam - 0.8, color=TINTA, linespacing=1.25)
    else:
        ax.text(x + w / 2, y + h / 2, titulo, ha="center", va="center", fontsize=tam, fontweight="bold", color=TINTA)


def _flecha(ax, a, b, color=TINTA2, ls="-", lw=1.0, estilo="-|>", rad=0.0):
    from matplotlib.patches import FancyArrowPatch
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=estilo, mutation_scale=10, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


def metodologia(nombre):
    _fuente()
    fig, ax = plt.subplots(figsize=(6.3, 2.25))
    ax.set_xlim(0, 6.3)
    ax.set_ylim(0, 2.25)
    ax.axis("off")
    etapas = [("1. Adquisición\nde datos", "Firmware de registro\nCampañas en\nCuranilahue\nBitácora de quemas"),
              ("2. Diseño\nfuera de línea", "Preprocesamiento\nCaracterísticas\nDetector y umbral\nLógica de decisión"),
              ("3. Implementación\nembebida", "Exportación de\nparámetros\nFirmware en C/C++"),
              ("4. Validación", "Evaluación cruzada\nComparación\nVerificación SIL\nRecursos y enlace")]
    w, h, y, x0, sep = 1.18, 1.5, 0.55, 0.04, 0.47
    artefactos = ["registros\nCSV", "parámetros\ndel modelo", "firmware"]
    for i, (t, d) in enumerate(etapas):
        x = x0 + i * (w + sep)
        _caja(ax, x, y, w, h, t, d, alto_titulo=0.3)
        if i < 3:
            _flecha(ax, (x + w + 0.02, y + h / 2), (x + w + sep - 0.02, y + h / 2))
            ax.text(x + w + sep / 2, y + h / 2 + 0.27, artefactos[i], ha="center", va="center", fontsize=6.8,
                    color=TINTA2, linespacing=1.1)
    x2 = x0 + 1 * (w + sep) + w / 2
    x4 = x0 + 3 * (w + sep) + w / 2
    ax.plot([x4, x4, x2], [y, 0.22, 0.22], color=NARANJA, lw=1.0, ls="--")
    _flecha(ax, (x2, 0.22), (x2, y - 0.01), color=NARANJA, ls="--")
    ax.text((x2 + x4) / 2, 0.11, "ajuste de parámetros a partir de los resultados", ha="center", va="center",
            fontsize=7.8, color=NARANJA)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(FIG / nombre, dpi=300)
    plt.close(fig)


def arquitectura(nombre):
    _fuente()
    fig, ax = plt.subplots(figsize=(6.3, 3.55))
    ax.set_xlim(0, 6.3)
    ax.set_ylim(0, 3.55)
    ax.axis("off")
    from matplotlib.patches import FancyBboxPatch
    # contenedores
    for x, w, t in ((0.03, 2.95, "Nodo sensor"), (3.32, 2.95, "Gateway")):
        ax.add_patch(FancyBboxPatch((x, 0.05), w, 2.55, boxstyle="round,pad=0,rounding_size=0.08", fc="white",
                                    ec=GRIS, lw=1.0))
        ax.text(x + 0.1, 2.48, t, ha="left", va="center", fontsize=10, fontweight="bold", color=TINTA)
        ax.add_patch(FancyBboxPatch((x + 0.1, 0.15), w - 0.2, 2.12, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc="none", ec=GRIS, lw=0.8, ls="--"))
        ax.text(x + 0.2, 2.13, "Placa Heltec WiFi LoRa 32 V3", ha="left", va="center", fontsize=8, color=TINTA2)
    # nodo sensor
    _caja(ax, 0.3, 1.05, 1.35, 0.85, "ESP32-S3", "características,\ndetector y decisión")
    _caja(ax, 2.2, 1.22, 0.64, 0.5, "OLED", fc=RELLENO_GRIS, ec=GRIS, tam=8.5)
    _caja(ax, 0.3, 0.27, 1.35, 0.42, "SX1262 (LoRa)", tam=8.5)
    _caja(ax, 0.25, 2.8, 1.45, 0.68, "Bosch BME688", "gas, temperatura,\nhumedad y presión", fc=RELLENO_ALERTA,
          ec=NARANJA)
    _flecha(ax, (1.3, 2.8), (1.3, 1.9), estilo="<|-|>")
    ax.text(1.38, 2.42, "I²C: SDA 4, SCL 5\ndirección 0x76", ha="left", va="center", fontsize=7.5, color=TINTA)
    _flecha(ax, (1.65, 1.47), (2.2, 1.47))
    ax.text(1.92, 1.40, "I²C: SDA 17,\nSCL 18", ha="center", va="top", fontsize=7, color=TINTA, linespacing=1.05)
    _flecha(ax, (0.975, 1.05), (0.975, 0.69), estilo="<|-|>")
    ax.text(1.06, 0.87, "SPI: NSS 8, DIO1 14, NRST 12, BUSY 13", ha="left", va="center", fontsize=7, color=TINTA)
    # gateway
    _caja(ax, 3.6, 1.05, 1.35, 0.85, "ESP32-S3", "validación y\nsalida JSON")
    _caja(ax, 5.42, 1.22, 0.72, 0.5, "OLED", fc=RELLENO_GRIS, ec=GRIS, tam=8.5)
    _caja(ax, 3.6, 0.27, 1.35, 0.42, "SX1262 (LoRa)", tam=8.5)
    _flecha(ax, (4.275, 0.69), (4.275, 1.05), estilo="<|-|>")
    ax.text(4.36, 0.87, "SPI e interrupción DIO1", ha="left", va="center", fontsize=7, color=TINTA)
    _flecha(ax, (4.95, 1.47), (5.42, 1.47))
    # servidor
    _caja(ax, 3.75, 2.8, 1.6, 0.68, "Servidor de monitoreo", "registro en Python\n(pySerial)", fc=RELLENO_GRIS,
          ec=GRIS)
    _flecha(ax, (4.7, 1.9), (4.7, 2.8))
    ax.text(4.78, 2.42, "USB serie\n115.200 bit/s", ha="left", va="center", fontsize=7.5, color=TINTA)
    # enlace LoRa
    _flecha(ax, (1.65, 0.48), (3.6, 0.48), color=AZUL, lw=1.8)
    ax.text(2.62, 0.62, "Enlace LoRa punto a punto", ha="center", va="bottom", fontsize=8, color=AZUL,
            fontweight="bold", bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
    ax.text(2.62, 0.34, "915 MHz, SF 9, 125 kHz", ha="center", va="top", fontsize=7.5, color=AZUL,
            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(FIG / nombre, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    metodologia("fig3_1_metodologia.png")
    arquitectura("fig3_2_arquitectura.png")
    dot(FLUJO, "fig3_3_flujo_nodo_sensor.png")
    print("Diagramas escritos en", FIG)
