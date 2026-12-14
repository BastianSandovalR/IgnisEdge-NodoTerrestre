"""Evaluación fuera de línea (Capítulo 4 de la memoria).

Protocolos: entrenar con el aire limpio de una campaña y evaluar con la otra (en ambos sentidos),
más la evaluación dentro de la campaña de septiembre como referencia optimista (es el modelo
cargado en el firmware). Todos los detectores comparten las mismas características, el mismo
criterio de umbral (percentil 99,5 de los datos normales de entrenamiento) y la misma lógica de
decisión del firmware.

Uso:  python analisis/02_evaluar.py      (escribe resultados/evaluacion.json y resultados/*.csv)
"""
import json

import numpy as np
import pandas as pd

from ignisedge import caracteristicas as C
from ignisedge import datos, decision, metricas
from ignisedge.detectores import DETECTORES, Mahalanobis

SALIDA = datos.RAIZ / "analisis" / "resultados"
PROTOCOLOS = [("septiembre", "septiembre"), ("septiembre", "agosto"), ("agosto", "septiembre")]
VARIANTES = {
    "Mahalanobis (5 características, firmware)": C.COLUMNAS,
    "Mahalanobis sin nivel absoluto (4 características)": ["Delta_Temp", "Delta_Hum", "Delta_Gas_%", "Varianza_Gas"],
    "Mahalanobis relativa (nivel R/R0 y varianza normalizada)": C.COLUMNAS_RELATIVAS,
}


def evaluar(det, cols, tr, te, campana_te):
    Xtr = tr.loc[tr["Humo_Real"] == 0, cols].values
    det.ajustar(Xtr)
    a = det.anomalia(te[cols].values)
    acum, alarma = decision.integrar(te.index, a, te["Delta_Gas_%"].values)
    ev = metricas.por_evento(alarma, datos.QUEMAS[campana_te])
    obs = metricas.por_observacion(te["Humo_Real"].values == 1, a)
    return {
        **obs, **{k: v for k, v in ev.items() if k != "episodios_falsos"},
        "episodios_falsos": [(str(i), str(f)) for i, f in ev["episodios_falsos"]],
        "transmisiones_firmware": int(alarma.sum()),
        "transmisiones_por_cambio": decision.transmisiones_por_cambio(alarma),
        "observaciones": int(len(te)),
        "umbral": det.umbral,
    }, alarma, acum


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    df = {c: C.calcular(datos.etiquetar(datos.cargar(c), c)) for c in ("agosto", "septiembre")}
    res, costos = [], {}
    for tr, te in PROTOCOLOS:
        for cls in DETECTORES:
            det = cls()
            r, alarma, acum = evaluar(det, C.COLUMNAS, df[tr], df[te], te)
            res.append({"entrenamiento": tr, "evaluacion": te, "detector": det.nombre, **r})
            if tr == "septiembre" and te == "septiembre":
                if isinstance(det, Mahalanobis):
                    pd.DataFrame({"acumulador": acum, "alarma": alarma}).to_csv(SALIDA / "alarma_mahalanobis_sep_sep.csv")
                costos[det.nombre] = {k: getattr(det, k)() for k in ("n_parametros", "n_nodos", "n_vectores") if hasattr(det, k)}
            print(f"{tr:>10} -> {te:<10} {det.nombre:<17} detectadas {r['detectadas']}/{r['eventos']}  "
                  f"falsas {r['falsas_alarmas']:>3}  ({r['fa_por_hora']:.3f}/h)  F1 {r['f1']:.3f}  "
                  f"lat {[None if np.isnan(x) else int(x) for x in r['latencias_s']]}")
        for nombre, cols in list(VARIANTES.items())[1:]:
            r, alarma, _ = evaluar(Mahalanobis(), cols, df[tr], df[te], te)
            res.append({"entrenamiento": tr, "evaluacion": te, "detector": nombre, **r})
            print(f"{tr:>10} -> {te:<10} {nombre[:40]:<40} detectadas {r['detectadas']}/{r['eventos']}  "
                  f"falsas {r['falsas_alarmas']:>3}  F1 {r['f1']:.3f}  lat {[None if np.isnan(x) else int(x) for x in r['latencias_s']]}")
    json.dump({"resultados": res, "costos": costos}, open(SALIDA / "evaluacion.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=lambda o: None if (isinstance(o, float) and np.isnan(o)) else o)
    pd.DataFrame(res).drop(columns=["episodios_falsos"]).to_csv(SALIDA / "evaluacion.csv", index=False)
    print("Costos:", costos)
