"""Figuras del Capítulo 4 a partir de los datos y de los resultados de 02_evaluar.py y 03_estadisticas.py.

Uso:  python analisis/04_figuras.py      (escribe figuras/*.png)"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager as fm

from ignisedge import caracteristicas as C
from ignisedge import datos, decision
from ignisedge.detectores import Mahalanobis

FIG = datos.RAIZ / "analisis" / "figuras"
RES = datos.RAIZ / "analisis" / "resultados"
AZUL, NARANJA, MORADO, VERDE, GRIS = "#1f6fae", "#d9663f", "#8a5aa8", "#3f8f5a", "#7a7a7a"
TINTA, TINTA2 = "#222222", "#555555"

for f in fm.findSystemFonts():
    if "Carlito" in f:
        fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": ["Carlito", "DejaVu Sans"], "font.size": 8.5, "axes.edgecolor": "#9a9a9a",
                     "axes.labelcolor": TINTA, "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.linewidth": 0.8,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "legend.frameon": False,
                     "axes.spines.top": False, "axes.spines.right": False})


def sombrear(ax, ventanas, etiqueta="Quema controlada", color=NARANJA):
    for i, (a, b) in enumerate(ventanas):
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=color, alpha=0.22, lw=0, label=etiqueta if i == 0 else None)


def guardar(fig, nombre):
    fig.savefig(FIG / nombre, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    sep = C.calcular(datos.etiquetar(datos.cargar("septiembre"), "septiembre"))
    ago = C.calcular(datos.etiquetar(datos.cargar("agosto"), "agosto"))

    # ---- Figura 4.1: campaña de septiembre completa
    m = sep.resample("1min").median()
    fig, ax = plt.subplots(3, 1, figsize=(4.75, 4.1), sharex=True, gridspec_kw={"height_ratios": [1.6, 1, 1]})
    ax[0].plot(m.index, m["Resistencia_Gas_Ohms"] / 1000, color=AZUL, lw=1.0, label="Resistencia de gas")
    ax[0].set_yscale("log")
    ax[0].set_yticks([20, 50, 100, 200, 300])
    ax[0].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}"))
    ax[0].yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax[0].set_ylabel("Resistencia (kΩ)")
    ax[1].plot(m.index, m["Temperatura_C"], color=TINTA2, lw=1.0)
    ax[1].set_ylabel("Temperatura (°C)")
    ax[2].plot(m.index, m["Humedad_%"], color=TINTA2, lw=1.0)
    ax[2].set_ylabel("Humedad relativa (%)")
    for a in ax:
        for i, (q0, _) in enumerate(datos.QUEMAS["septiembre"]):
            a.axvline(pd.Timestamp(q0), color=NARANJA, lw=1.1, ls="--", label="Inicio de quema controlada" if i == 0 else None)
        a.axvline(pd.Timestamp(datos.PERTURBACIONES["septiembre"][0][0]), color=MORADO, lw=1.1, ls=":",
                  label="Encendido de vehículo")
    ax[0].legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=7, columnspacing=1.2, handlelength=1.8)
    ax[2].xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %H:%M"))
    ax[2].xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 12]))
    fig.align_ylabels(ax)
    fig.tight_layout()
    guardar(fig, "fig4_1_campana_septiembre.png")

    # ---- Figura 4.2: perfil horario del aire limpio en ambas campañas
    fig, ax = plt.subplots(2, 1, figsize=(4.9, 3.3), sharex=True)
    for df, nombre, color in ((ago, "Agosto", VERDE), (sep, "Septiembre", AZUL)):
        n = df[df["Humo_Real"] == 0]
        g = n.groupby(n.index.hour)
        q = g["Resistencia_Gas_Ohms"].quantile([0.25, 0.5, 0.75]).unstack() / 1000
        ax[0].fill_between(q.index, q[0.25], q[0.75], color=color, alpha=0.18, lw=0)
        ax[0].plot(q.index, q[0.5], color=color, lw=1.8, marker="o", ms=3.5, label=nombre)
        h = g["Humedad_%"].median()
        ax[1].plot(h.index, h.values, color=color, lw=1.8, marker="o", ms=3.5, label=nombre)
    ax[0].set_ylabel("Resistencia (kΩ)")
    ax[1].set_ylabel("Humedad relativa (%)")
    ax[1].set_xlabel("Hora del día")
    ax[1].set_xticks(range(0, 24, 2))
    ax[0].legend(loc="upper left", ncol=2, fontsize=8)
    fig.align_ylabels(ax)
    fig.tight_layout()
    guardar(fig, "fig4_2_perfil_horario.png")

    # ---- Figura 4.3: encendido de vehículo frente a una quema
    vent = [("Encendido de vehículo", "2026-09-04 10:33", "2026-09-04 10:50", datos.PERTURBACIONES["septiembre"], MORADO),
            ("Quema controlada 1", "2026-09-04 14:33", "2026-09-04 14:50", datos.QUEMAS["septiembre"][:1], NARANJA)]
    fig, ax = plt.subplots(2, 2, figsize=(4.9, 3.4), sharey="row")
    for j, (tit, a, b, w, col) in enumerate(vent):
        s = sep.loc[a:b]
        ax[0, j].plot(s.index, s["Resistencia_Gas_Ohms"] / 1000, color="#b9c7d3", lw=0.8, label="Cruda")
        ax[0, j].plot(s.index, s["Gas_EMA"] / 1000, color=AZUL, lw=1.6, label="EMA (α = 0,1)")
        ax[1, j].plot(s.index, s["Delta_Gas_%"], color=AZUL, lw=1.2)
        ax[0, j].set_title(tit, fontsize=8.5, color=TINTA)
        for i in (0, 1):
            sombrear(ax[i, j], w, None, col)
            ax[i, j].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
            ax[i, j].xaxis.set_major_locator(mdates.MinuteLocator(byminute=range(0, 60, 5)))
    ax[0, 0].set_ylabel("Resistencia (kΩ)")
    ax[1, 0].set_ylabel("Δ%  (k = 10)")
    ax[0, 0].legend(loc="lower left", fontsize=7)
    fig.align_ylabels(ax[:, 0])
    fig.tight_layout()
    guardar(fig, "fig4_3_vehiculo_vs_quema.png")

    # ---- Figura 4.4: detector y decisión en la quema 1 de septiembre (modelo del firmware)
    det = Mahalanobis().ajustar(sep.loc[sep["Humo_Real"] == 0, C.COLUMNAS].values)
    d = pd.Series(det.puntuar(sep[C.COLUMNAS].values), index=sep.index)
    acum, alarma = decision.integrar(sep.index, d.values > det.umbral, sep["Delta_Gas_%"].values)
    a, b = "2026-09-04 14:33", "2026-09-04 15:08"
    fig, ax = plt.subplots(2, 1, figsize=(4.9, 3.3), sharex=True)
    ax[0].plot(d.loc[a:b].index, d.loc[a:b], color=AZUL, lw=1.0, label="Distancia de Mahalanobis")
    ax[0].axhline(det.umbral, color=TINTA, ls="--", lw=1.0, label=f"Umbral ({det.umbral:.2f})".replace(".", ","))
    ax[0].set_yscale("log")
    ax[0].set_ylabel("D$_M$")
    ax[1].plot(acum.loc[a:b].index, acum.loc[a:b], color=NARANJA, lw=1.4, label="Acumulador B$_t$")
    ax[1].axhline(decision.B_UMBRAL, color=TINTA, ls="--", lw=1.0, label="Umbral de alarma (25)")
    on = alarma.loc[a:b]
    t0 = on[on].index[0]
    for x in ax:
        sombrear(x, datos.QUEMAS["septiembre"][:1])
        x.axvline(t0, color="#b3261e", lw=1.0)
    ax[1].annotate("primera alerta", xy=(t0, 25), xytext=(t0 + pd.Timedelta(minutes=11), 42), fontsize=7.5,
                   color=TINTA, arrowprops=dict(arrowstyle="->", lw=0.7, color=TINTA2))
    ax[1].set_ylabel("Acumulador")
    ax[1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax[0].legend(loc="upper right", fontsize=7)
    ax[1].legend(loc="upper right", fontsize=7)
    fig.align_ylabels(ax)
    fig.tight_layout()
    guardar(fig, "fig4_4_detector_quema1.png")

    # ---- Figura 4.5: probabilidad de recepción sin colisión frente al número de nodos
    est = json.load(open(RES / "estadisticas.json", encoding="utf-8"))
    ev = json.load(open(RES / "evaluacion.json", encoding="utf-8"))
    r = [x for x in ev["resultados"] if x["detector"] == "Mahalanobis" and x["entrenamiento"] == "septiembre"
         and x["evaluacion"] == "septiembre"][0]
    horas = r["horas"]
    # Ocupación media de un nodo en la campaña de septiembre, como en la tabla de volumen de transmisiones:
    # todas las lecturas registradas (cadencia efectiva de la campaña) o solo las alertas del firmware evaluado.
    g_lect = r["observaciones"] * est["lora"]["toa_lectura_ms"] / 1000 / (horas * 3600)
    g_alerta = r["transmisiones_firmware"] * est["lora"]["toa_alerta_ms"] / 1000 / (horas * 3600)
    n = np.arange(1, 21)
    fig, ax = plt.subplots(figsize=(4.7, 2.5))
    ax.plot(n, 100 * np.exp(-2 * g_lect * (n - 1)), color=NARANJA, lw=2, marker="o", ms=3.5,
            label="Transmisión de todas las lecturas (modo de registro)")
    ax.plot(n, 100 * np.exp(-2 * g_alerta * (n - 1)), color=AZUL, lw=2, marker="o", ms=3.5,
            label="Transmisión solo de alertas (firmware evaluado)")
    ax.set_xlabel("Número de nodos que comparten el canal")
    ax.set_ylabel("Paquetes sin colisión (%)")
    ax.set_ylim(0, 105)
    ax.set_xticks([1, 5, 10, 15, 20])
    ax.legend(loc="center right", fontsize=7.5)
    fig.tight_layout()
    guardar(fig, "fig4_5_aloha.png")
    print("Figuras escritas en", FIG, "| G por nodo (lecturas, alertas):", round(g_lect, 4), round(g_alerta, 5))
