"""Resumen de la medición de tiempos en el hardware (programas *_medicion del firmware).

Lee el registro del monitor serie (líneas MED,... del programa de detección y MEDR,... del programa de registro)
y calcula el período del ciclo y el tiempo de cada etapa: media, desviación estándar, mínimo, percentil 95 y máximo.

Uso:  python analisis/08_tiempos_firmware.py registro_inferencia.txt [registro_recoleccion.txt]
      (escribe resultados/tiempos_firmware.json)
"""
import json
import sys

import numpy as np

from ignisedge import datos

SALIDA = datos.RAIZ / "analisis" / "resultados"
CAMPOS = {"MED": ["n", "periodo_us", "lectura_us", "inferencia_us", "tx_us", "pantalla_us", "sombra_us",
                  "buffer_lleno", "alarma"],
          "MEDR": ["n", "periodo_us", "lectura_us", "tx_us", "pantalla_us", "sombra_us"]}


def leer(ruta):
    filas = {"MED": [], "MEDR": []}
    errores = 0
    for linea in open(ruta, encoding="utf-8", errors="ignore"):
        linea = linea.strip()
        if "MED_ERROR_LECTURA" in linea:
            errores += 1
            continue
        for pref in ("MEDR", "MED"):
            if linea.startswith(pref + ",") and not linea.startswith(pref + ",n,"):
                v = linea.split(",")[1:]
                if len(v) == len(CAMPOS[pref]) and all(x.isdigit() for x in v):
                    filas[pref].append([int(x) for x in v])
                break
    return {k: np.array(v) for k, v in filas.items() if v}, errores


def estad(x):
    x = np.asarray(x, float)
    return {"n": int(len(x)), "media": float(x.mean()), "de": float(x.std(ddof=1)) if len(x) > 1 else 0.0,
            "min": float(x.min()), "p95": float(np.percentile(x, 95)), "max": float(x.max())}


if __name__ == "__main__":
    res = {}
    for ruta in sys.argv[1:]:
        filas, errores = leer(ruta)
        for pref, a in filas.items():
            c = {k: a[:, i] for i, k in enumerate(CAMPOS[pref])}
            ok = c["periodo_us"] > 0
            if pref == "MED":
                ok &= c["buffer_lleno"] == 1
            r = {"archivo": ruta, "ciclos": int(ok.sum()), "errores_lectura": errores,
                 "periodo_ms": estad(c["periodo_us"][ok] / 1000)}
            for k in CAMPOS[pref][2:]:
                if k.endswith("_us"):
                    r[k] = estad(c[k][ok])
            if pref == "MED":
                r["ciclos_con_alarma"] = int((c["alarma"][ok] == 1).sum())
                r["inferencia_us_sin_alarma"] = estad(c["inferencia_us"][ok & (c["alarma"] == 0)])
            res["deteccion" if pref == "MED" else "registro"] = r
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "tiempos_firmware.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    for k, r in res.items():
        p = r["periodo_ms"]
        print(f"{k}: {r['ciclos']} ciclos | período {p['media']:.2f} ± {p['de']:.2f} ms "
              f"(mín {p['min']:.2f}, p95 {p['p95']:.2f}, máx {p['max']:.2f})")
        for e in [x for x in r if x.endswith("_us") and isinstance(r[x], dict)]:
            s = r[e]
            print(f"   {e}: media {s['media']:.1f} µs, mín {s['min']:.0f}, p95 {s['p95']:.0f}, máx {s['max']:.0f}")
