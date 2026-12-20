"""Análisis complementarios solicitados en la revisión de la memoria (Capítulos 3 y 4).

- Cortes del registro (intervalos > 10 s): número, tiempo total, duración y efecto en las características.
- Presión: variación y correlación con la resistencia de gas.
- Matriz de correlación de las características estandarizadas y número de condición de Σ.
- Observaciones de recuperación posteriores a las quemas que quedan etiquetadas como normales.
- Sensibilidad del detector a k, n, α y al percentil del umbral.
- Contribución del filtro asimétrico y del integrador con fuga (ablación).

Uso:  python analisis/06_analisis_complementario.py      (escribe resultados/complementario.json)
"""
import json

import numpy as np
import pandas as pd

from ignisedge import datos, decision, metricas
from ignisedge.detectores import Mahalanobis, UmbralEstatico
import ignisedge.detectores as D

SALIDA = datos.RAIZ / "analisis" / "resultados"
PROTOCOLOS = {"P1": ("septiembre", "septiembre"), "P2": ("septiembre", "agosto"), "P3": ("agosto", "septiembre")}
BASE = {"alfa_gas": 0.10, "alfa_th": 0.01, "k": 10, "n": 10}
COLS = ["Gas_EMA", "Delta_Temp", "Delta_Hum", "Delta_Gas_%", "Varianza_Gas"]


def caracteristicas(df, alfa_gas=0.10, alfa_th=0.01, k=10, n=10):
    """Igual que ignisedge.caracteristicas.calcular, con los parámetros como argumentos."""
    df = df.copy()
    t = df["Temperatura_C"].ewm(alpha=alfa_th, adjust=False).mean()
    h = df["Humedad_%"].ewm(alpha=alfa_th, adjust=False).mean()
    g = df["Resistencia_Gas_Ohms"].ewm(alpha=alfa_gas, adjust=False).mean()
    df["Gas_EMA"] = g
    df["Delta_Temp"] = t - t.shift(k)
    df["Delta_Hum"] = h - h.shift(k)
    df["Delta_Gas_%"] = (g - g.shift(k)) / g.shift(k) * 100
    df["Varianza_Gas"] = g.rolling(window=n).var()
    return df.dropna()


def evaluar(f, tr, te, percentil=99.5, asimetrico=True, integrador=True, detector=Mahalanobis, cols=COLS):
    D.PERCENTIL = percentil
    det = detector().ajustar(f[tr].loc[f[tr]["Humo_Real"] == 0, cols].values)
    D.PERCENTIL = 99.5
    x = f[te]
    a = det.anomalia(x[cols].values)
    if integrador:
        _, alarma = decision.integrar(x.index, a, x["Delta_Gas_%"].values, asimetrico=asimetrico)
    else:   # sin integrador: alarma en cada observación anómala (filtrada si corresponde)
        _, alarma = decision.integrar(x.index, a, x["Delta_Gas_%"].values, asimetrico=asimetrico,
                                      u=decision.B_UMBRAL, v=decision.B_UMBRAL)
    ev = metricas.por_evento(alarma, datos.QUEMAS[te])
    lat = [x for x in ev["latencias_s"] if not np.isnan(x)]
    return {"detectadas": ev["detectadas"], "eventos": ev["eventos"], "falsas": ev["falsas_alarmas"],
            "min_falsa": round(ev["minutos_falsa_alarma"], 1),
            "lat_min": min(lat) if lat else None, "lat_max": max(lat) if lat else None,
            "transmisiones": int(alarma.sum())}


if __name__ == "__main__":
    crudo = {c: datos.etiquetar(datos.cargar(c), c) for c in ("agosto", "septiembre")}
    res = {"cortes": {}, "presion": {}, "correlacion": {}, "recuperacion": {}, "sensibilidad": [], "ablacion": []}

    # 1. Cortes del registro
    for c, df in crudo.items():
        dt = df.index.to_series().diff().dt.total_seconds().dropna()
        cortes = dt[dt > 10]
        quemas = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in datos.QUEMAS[c]]
        cerca = sum(any(a - pd.Timedelta(minutes=15) <= t <= b + pd.Timedelta(minutes=15) for a, b in quemas)
                    for t in cortes.index)
        res["cortes"][c] = {
            "n": int(len(cortes)), "total_min": float(cortes.sum() / 60),
            "perdido_min": float((cortes - dt[dt <= 10].mean()).sum() / 60),
            "mediana_s": float(cortes.median()) if len(cortes) else 0.0,
            "p90_s": float(cortes.quantile(0.9)) if len(cortes) else 0.0,
            "max_s": float(cortes.max()) if len(cortes) else 0.0,
            "mayores_60s": int((cortes > 60).sum()),
            "fraccion_tiempo": float(cortes.sum() / (df.index[-1] - df.index[0]).total_seconds()),
            "por_hora_del_dia": {int(h): int(v) for h, v in cortes.groupby(cortes.index.hour).size().items()},
            "dentro_15min_de_quema": int(cerca),
        }
    # 2. Presión
    for c, df in crudo.items():
        n = df[df["Humo_Real"] == 0]
        p = n["Presion_hPa"]
        res["presion"][c] = {"min": float(p.min()), "max": float(p.max()),
                             "max_cambio_10min_hPa": float(p.resample("10min").mean().diff().abs().max()),
                             "corr_gas": float(n["Resistencia_Gas_Ohms"].corr(p)),
                             "corr_gas_quemas": float(df.loc[df["Humo_Real"] == 1, "Resistencia_Gas_Ohms"].corr(
                                 df.loc[df["Humo_Real"] == 1, "Presion_hPa"]))}
    # 3. Correlación de las características estandarizadas y condicionamiento de Σ
    f = {c: caracteristicas(df) for c, df in crudo.items()}
    for c in f:
        X = f[c].loc[f[c]["Humo_Real"] == 0, COLS].values
        Z = (X - X.mean(0)) / X.std(0, ddof=0)
        S = np.cov(Z.T)
        res["correlacion"][c] = {"matriz": np.round(np.corrcoef(Z.T), 3).tolist(),
                                 "cond": float(np.linalg.cond(S)),
                                 "autovalor_min": float(np.linalg.eigvalsh(S).min()),
                                 "mu_max_abs": float(np.abs(Z.mean(0)).max()),
                                 "dif_pinv_inv": float(np.abs(np.linalg.pinv(S) - np.linalg.inv(S)).max())}
    # 4. Recuperación posterior a las quemas etiquetada como normal (30 min) y vehículo
    for c in f:
        x = f[c]
        rec = sum(int(((x.index > pd.Timestamp(b)) & (x.index <= pd.Timestamp(b) + pd.Timedelta(minutes=30))
                       & (x["Humo_Real"] == 0)).sum()) for _, b in datos.QUEMAS[c])
        veh = sum(int(((x.index >= pd.Timestamp(a)) & (x.index <= pd.Timestamp(b))).sum())
                  for a, b in datos.PERTURBACIONES.get(c, []))
        res["recuperacion"][c] = {"obs_recuperacion_30min": rec, "obs_vehiculo": veh,
                                  "obs_normales": int((x["Humo_Real"] == 0).sum())}
    # Excedencias del umbral en datos normales y fracción eliminada por el filtro (P1)
    det = Mahalanobis().ajustar(f["septiembre"].loc[f["septiembre"]["Humo_Real"] == 0, COLS].values)
    xn = f["septiembre"][f["septiembre"]["Humo_Real"] == 0]
    exc = det.anomalia(xn[COLS].values)
    res["filtro_P1"] = {"excedencias": int(exc.sum()),
                        "eliminadas_por_filtro": int((exc & (xn["Delta_Gas_%"].values >= 0)).sum())}

    # 5. Sensibilidad (parámetros uno a la vez respecto de la configuración del firmware)
    variantes = [("Configuración del firmware", {}, 99.5)]
    variantes += [(f"k = {v}", {"k": v}, 99.5) for v in (5, 20)]
    variantes += [(f"n = {v}", {"n": v}, 99.5) for v in (5, 20)]
    variantes += [(f"α (gas) = {v}", {"alfa_gas": v}, 99.5) for v in (0.05, 0.2)]
    variantes += [(f"α (T y HR) = {v}", {"alfa_th": v}, 99.5) for v in (0.005, 0.02)]
    variantes += [(f"Percentil {p}", {}, p) for p in (99.0, 99.9)]
    cache = {}
    for nombre, cambio, pct in variantes:
        par = {**BASE, **cambio}
        clave = tuple(sorted(par.items()))
        if clave not in cache:
            cache[clave] = {c: caracteristicas(df, **par) for c, df in crudo.items()}
        fx = cache[clave]
        fila = {"variante": nombre}
        for p, (tr, te) in PROTOCOLOS.items():
            fila[p] = evaluar(fx, tr, te, percentil=pct)
        res["sensibilidad"].append(fila)
        print(nombre, {p: (fila[p]["detectadas"], fila[p]["falsas"], fila[p]["lat_min"], fila[p]["lat_max"])
                       for p in PROTOCOLOS})

    # 6. Ablación de la lógica de decisión
    for nombre, kw in [("Filtro e integrador (firmware)", {}),
                       ("Sin filtro asimétrico", {"asimetrico": False}),
                       ("Sin integrador (alarma en cada excedencia filtrada)", {"integrador": False}),
                       ("Sin filtro ni integrador", {"asimetrico": False, "integrador": False}),
                       ("Sin ΔT ni ΔH (3 características)", {"cols": ["Gas_EMA", "Delta_Gas_%", "Varianza_Gas"]}),
                       ("Umbral estático sin filtro ni integrador", {"asimetrico": False, "integrador": False,
                                                                     "detector": UmbralEstatico})]:
        fila = {"variante": nombre}
        for p, (tr, te) in PROTOCOLOS.items():
            fila[p] = evaluar(f, tr, te, **kw)
        res["ablacion"].append(fila)
        print(nombre, {p: (fila[p]["detectadas"], fila[p]["falsas"], fila[p]["min_falsa"], fila[p]["lat_min"],
                           fila[p]["lat_max"]) for p in PROTOCOLOS})

    json.dump(res, open(SALIDA / "complementario.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ("cortes", "presion", "recuperacion", "filtro_P1")}, indent=1, ensure_ascii=False))
    for c in res["correlacion"]:
        print(c, {k: v for k, v in res["correlacion"][c].items() if k != "matriz"})
        for fila in res["correlacion"][c]["matriz"]:
            print("   ", fila)
