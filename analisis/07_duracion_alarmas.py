"""Duración de las alarmas por quema y efecto de acotar el acumulador del integrador con fuga.

Para el modelo de cada protocolo (configuración del firmware) calcula, por quema: inicio y fin del episodio de
alarma, duración, tiempo que la alarma sigue activa después del fin etiquetado de la quema, máximo del acumulador
y ciclos en alarma. Repite el cálculo con un tope para el acumulador (B <= tope), que el firmware evaluado no tiene.

Uso:  python analisis/07_duracion_alarmas.py      (escribe resultados/duracion_alarmas.json)
"""
import json

import numpy as np
import pandas as pd

from ignisedge import datos, decision, metricas
from ignisedge.detectores import Mahalanobis

SALIDA = datos.RAIZ / "analisis" / "resultados"
PROTOCOLOS = {"P1": ("septiembre", "septiembre"), "P2": ("septiembre", "agosto"), "P3": ("agosto", "septiembre")}
COLS = ["Gas_EMA", "Delta_Temp", "Delta_Hum", "Delta_Gas_%", "Varianza_Gas"]
TOPES = [None, 50.0, 35.0]
NOMBRES = {"agosto": ["A1", "A2"], "septiembre": ["S1", "S2", "S3", "S4", "S5"]}


def caracteristicas(df):
    from ignisedge import caracteristicas as C
    return C.calcular(df)


def analizar(f, tr, te, tope):
    det = Mahalanobis().ajustar(f[tr].loc[f[tr]["Humo_Real"] == 0, COLS].values)
    x = f[te]
    a = det.anomalia(x[COLS].values)
    b, alarma = decision.integrar(x.index, a, x["Delta_Gas_%"].values, tope=tope)
    dt = x.index.to_series().diff().dt.total_seconds().fillna(0).values
    eps = metricas.episodios(alarma)
    quemas = [(pd.Timestamp(i), pd.Timestamp(j)) for i, j in datos.QUEMAS[te]]
    filas = []
    for nombre, (qi, qf) in zip(NOMBRES[te], quemas):
        propios = [e for e in eps if qi - metricas.TOLERANCIA <= e[0] <= qf + metricas.MARGEN]
        if not propios:
            filas.append({"quema": nombre, "detectada": False})
            continue
        ei, ef = propios[0][0], propios[-1][1]
        sel = (x.index >= ei) & (x.index <= ef)
        # interrupciones de la alarma dentro del episodio (salidas de alarma seguidas de reingreso)
        al = alarma.values[sel]
        cortes = int(np.sum(al[1:] & ~al[:-1]))
        filas.append({
            "quema": nombre, "detectada": True,
            "inicio_alarma": str(ei), "fin_alarma": str(ef),
            "duracion_quema_min": round((qf - qi).total_seconds() / 60, 1),
            "duracion_alarma_min": round((ef - ei).total_seconds() / 60, 1),
            "despues_de_quema_min": round((ef - qf).total_seconds() / 60, 1),
            "b_max": round(float(b.values[sel].max()), 1),
            "ciclos_alarma": int(alarma.values[sel].sum()),
            "minutos_en_alarma": round(float(dt[sel & alarma.values].sum()) / 60, 1),
            "reingresos": cortes,
        })
    ev = metricas.por_evento(alarma, datos.QUEMAS[te])
    lat = [v for v in ev["latencias_s"] if not np.isnan(v)]
    return {"quemas": filas, "detectadas": ev["detectadas"], "eventos": ev["eventos"],
            "falsas": ev["falsas_alarmas"], "min_falsa": round(ev["minutos_falsa_alarma"], 1),
            "lat_min": min(lat) if lat else None, "lat_max": max(lat) if lat else None,
            "latencias_s": [None if np.isnan(v) else round(v) for v in ev["latencias_s"]],
            "ciclos_alarma_total": int(alarma.sum()),
            "minutos_alarma_total": round(float(dt[alarma.values].sum()) / 60, 1),
            "minutos_quema_total": round(sum((j - i).total_seconds() for i, j in quemas) / 60, 1)}


if __name__ == "__main__":
    crudo = {c: datos.etiquetar(datos.cargar(c), c) for c in ("agosto", "septiembre")}
    f = {c: caracteristicas(df) for c, df in crudo.items()}
    res = {}
    for p, (tr, te) in PROTOCOLOS.items():
        res[p] = {("sin_tope" if t is None else f"tope_{int(t)}"): analizar(f, tr, te, t) for t in TOPES}
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "duracion_alarmas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    for p in res:
        for k, r in res[p].items():
            print(p, k, "det", r["detectadas"], "/", r["eventos"], "FA", r["falsas"], f"({r['min_falsa']} min)",
                  "lat", r["lat_min"], "-", r["lat_max"], "| ciclos alarma", r["ciclos_alarma_total"],
                  "min alarma", r["minutos_alarma_total"], "min quema", r["minutos_quema_total"])
            for q in r["quemas"]:
                if q["detectada"]:
                    print("    ", q["quema"], "quema", q["duracion_quema_min"], "alarma", q["duracion_alarma_min"],
                          "después", q["despues_de_quema_min"], "Bmax", q["b_max"], "en alarma", q["minutos_en_alarma"],
                          "reingresos", q["reingresos"])
                else:
                    print("    ", q["quema"], "NO detectada")
