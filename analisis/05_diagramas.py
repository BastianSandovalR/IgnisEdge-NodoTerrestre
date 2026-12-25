"""Diagramas del Capítulo 3 (Figuras 3.1, 3.2 y 3.5: metodología, arquitectura y diagrama de flujo del nodo sensor).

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
  labelloc=b; fontsize=12; label="τ = 7,744   u = 1,5   v = 0,2   B* = 25   k = 10";
  node [fontsize=13, margin="0.08,0.05"];
  ini   [label="Inicio de ciclo\n(período nominal de 1,5 s)", fillcolor="white"];
  lee   [label="Lectura con calefactor\\na 320 °C durante 150 ms"];
  ema   [label="Actualizar EMA y\\nbúferes de 10 valores"];
  buf   [label="¿Búferes\\nllenos?", shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
  car   [label=<Calcular características<br/>y distancia D<sub>M</sub>>];
  est   [label="¿t < 15 min?", shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
  cero  [label="B ← 0", fillcolor="{RELLENO_GRIS}", color="{GRIS}"];
  ano   [label=<¿D<sub>M</sub> &gt; τ y<br/>Δ%<sub>k</sub>R<sub>e</sub> &lt; 0?>, shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
  sube  [label="B ← B + u"];
  baja  [label="B ← máx(0, B − v)"];
  ala   [label="¿B ≥ B*?", shape=diamond, style=filled, fillcolor="white", margin="0.02,0.02"];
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
    """Etapas de la metodología (adaptación iterativa de CRISP-DM) y las dos iteraciones realizadas."""
    _fuente()
    fig, ax = plt.subplots(figsize=(6.3, 3.3))
    ax.set_xlim(0, 6.3)
    ax.set_ylim(0, 3.3)
    ax.axis("off")
    etapas = [("1. Adquisición\nde datos", "Firmware de registro\nCampañas en\nCuranilahue\nBitácora de quemas"),
              ("2. Diseño\nfuera de línea", "Preprocesamiento\nCaracterísticas\nDetector y umbral\nLógica de decisión"),
              ("3. Implementación\nembebida", "Exportación de\nparámetros\nFirmware en C/C++"),
              ("4. Validación", "Evaluación entre\ncampañas\nComparación\nVerificación SIL\nControl negativo")]
    w, h, y, x0, sep = 1.18, 1.5, 1.62, 0.04, 0.47
    artefactos = ["registros\nCSV", "parámetros\ndel modelo", "firmware"]
    for i, (t, d) in enumerate(etapas):
        x = x0 + i * (w + sep)
        _caja(ax, x, y, w, h, t, d, alto_titulo=0.3)
        if i < 3:
            _flecha(ax, (x + w + 0.02, y + h / 2), (x + w + sep - 0.02, y + h / 2))
            ax.text(x + w + sep / 2, y + h / 2 + 0.27, artefactos[i], ha="center", va="center", fontsize=6.8,
                    color=TINTA2, linespacing=1.1)
    x1 = x0 + w / 2
    x4 = x0 + 3 * (w + sep) + w / 2
    ax.plot([x4, x4, x1], [y, 1.36, 1.36], color=NARANJA, lw=1.0, ls="--")
    _flecha(ax, (x1, 1.36), (x1, y - 0.01), color=NARANJA, ls="--")
    ax.text((x1 + x4) / 2, 1.46, "revisión del diseño y nueva iteración", ha="center", va="center",
            fontsize=7.8, color=NARANJA, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
    filas = [("Iteración 1", "Campaña de agosto  →  detector preliminar  →  firmware  →  "
                              "control negativo en Concepción (3 de septiembre)"),
             ("Iteración 2", "Campaña de septiembre  →  modelo del firmware  →  firmware  →  "
                              "evaluación entre campañas y verificación SIL")]
    for j, (t, d) in enumerate(filas):
        yy = 0.82 - j * 0.5
        _caja(ax, 0.04, yy, 6.2, 0.4, "", "", fc=RELLENO_GRIS, ec=GRIS)
        ax.text(0.16, yy + 0.2, t, ha="left", va="center", fontsize=8.2, fontweight="bold", color=TINTA)
        ax.text(1.05, yy + 0.2, d, ha="left", va="center", fontsize=7.6, color=TINTA)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(FIG / nombre, dpi=300)
    plt.close(fig)


def arquitectura(nombre):
    _fuente()
    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    ax.set_xlim(0, 6.3)
    ax.set_ylim(0, 3.6)
    ax.axis("off")
    from matplotlib.patches import FancyBboxPatch
    nodos = ((0.03, "Nodo sensor", "sensor_recoleccion\nsensor_inferencia"),
             (3.32, "Gateway", "pasarela_recoleccion\npasarela_inferencia"))
    for x, t, prog in nodos:
        ax.add_patch(FancyBboxPatch((x, 0.05), 2.95, 2.6, boxstyle="round,pad=0,rounding_size=0.08", fc="white",
                                    ec=GRIS, lw=1.0))
        ax.text(x + 0.1, 2.53, t, ha="left", va="center", fontsize=10, fontweight="bold", color=TINTA)
        ax.add_patch(FancyBboxPatch((x + 0.1, 0.15), 2.75, 2.17, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc="none", ec=GRIS, lw=0.8, ls="--"))
        ax.text(x + 2.78, 2.2, "Heltec WiFi LoRa 32 V4", ha="right", va="center", fontsize=7.8, color=TINTA2)
        # ESP32-S3 con los programas que ejecuta
        _caja(ax, x + 0.27, 1.02, 1.3, 0.95, "ESP32-S3", prog, tam=7.6)
        # OLED por I2C
        _caja(ax, x + 2.2, 1.22, 0.62, 0.5, "OLED", fc=RELLENO_GRIS, ec=GRIS, tam=8.5)
        _flecha(ax, (x + 1.57, 1.47), (x + 2.2, 1.47))
        ax.text(x + 1.885, 1.4, "I²C\nSDA 17\nSCL 18", ha="center", va="top", fontsize=6.6, color=TINTA,
                linespacing=1.05)
        # transceptor por SPI
        _caja(ax, x + 0.27, 0.27, 1.3, 0.42, "SX1262 (LoRa)", tam=8.5)
        _flecha(ax, (x + 0.92, 1.02), (x + 0.92, 0.69), estilo="<|-|>")
        ax.text(x + 1.0, 0.855, "SPI: NSS 8, NRST 12, BUSY 13\ninterrupción: DIO1 14", ha="left", va="center",
                fontsize=6.6, color=TINTA, linespacing=1.1)
    # sensor externo
    _caja(ax, 0.2, 2.86, 1.5, 0.66, "Bosch BME688", "gas, temperatura,\nhumedad y presión", fc=RELLENO_ALERTA,
          ec=NARANJA)
    _flecha(ax, (1.25, 2.86), (1.25, 1.97), estilo="<|-|>")
    ax.text(1.33, 2.76, "I²C: SDA 4, SCL 5, dirección 0x76", ha="left", va="center", fontsize=6.6, color=TINTA)
    # servidor
    _caja(ax, 3.45, 2.86, 1.7, 0.66, "Servidor de monitoreo", "registro en Python\n(pySerial)", fc=RELLENO_GRIS,
          ec=GRIS)
    _flecha(ax, (4.54, 1.97), (4.54, 2.86))
    ax.text(4.62, 2.76, "USB serie, 115.200 bit/s", ha="left", va="center", fontsize=6.6, color=TINTA)
    # enlace LoRa
    _flecha(ax, (1.57, 0.48), (3.59, 0.48), color=AZUL, lw=1.8)
    ax.text(1.66, 0.57, "Enlace LoRa punto a punto", ha="left", va="bottom", fontsize=7.0, color=AZUL,
            fontweight="bold")
    ax.text(1.66, 0.39, "915 MHz, SF 9, 125 kHz", ha="left", va="top", fontsize=6.8, color=AZUL)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(FIG / nombre, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    metodologia("fig3_1_metodologia.png")
    arquitectura("fig3_2_arquitectura.png")
    dot(FLUJO, "fig3_3_flujo_nodo_sensor.png")
    print("Diagramas escritos en", FIG)
