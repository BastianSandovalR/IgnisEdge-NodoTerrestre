"""Resumen de la medición de tiempos en el hardware (programas *_medicion del firmware).

Lee el registro del monitor serie (líneas MED,... del programa de detección y MEDR,... del programa de registro)
y calcula el período del ciclo y el tiempo de cada etapa: media, desviación estándar, mínimo, percentil 95 y máximo.

Uso:  python analisis/08_tiempos_firmware.py [--descartar=N] registro_inferencia.txt [registro_recoleccion.txt]
      (escribe resultados/tiempos_firmware.json)

--descartar=N  ciclos que se descartan al comienzo de cada registro (por omisión 1): el primer ciclo registrado
               coincide con la conexión del monitor serie y dura más que los demás.
--estabilizacion=N  primer ciclo posterior a los 15 min de estabilización del programa de detección (opcional). El
               registro no incluye millis(); el ciclo se identifica por el aumento del tiempo de inferencia, que desde
               ese momento incluye la regla del integrador.

Además resume los intervalos entre registros de las dos campañas (resolución de 1 s): un ciclo constante aparece como
una mezcla de dos intervalos consecutivos, y la pérdida de un mensaje aislado produce un intervalo del doble.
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
    descartar, estab = 1, None
    rutas = []
    for arg in sys.argv[1:]:
        if arg.startswith("--descartar="):
            descartar = int(arg.split("=", 1)[1])
        elif arg.startswith("--estabilizacion="):
            estab = int(arg.split("=", 1)[1])
        else:
            rutas.append(arg)
    for ruta in rutas:
        filas, errores = leer(ruta)
        for pref, a in filas.items():
            c = {k: a[:, i] for i, k in enumerate(CAMPOS[pref])}
            ok = c["periodo_us"] > 0
            ok[:descartar] = False
            descartados = [{"n": int(c["n"][i]), "periodo_ms": c["periodo_us"][i] / 1000} for i in range(min(descartar, len(ok)))]
            if pref == "MED":
                ok &= c["buffer_lleno"] == 1
            r = {"archivo": ruta.split("/")[-1], "ciclos": int(ok.sum()), "errores_lectura": errores,
                 "ciclos_descartados": descartados,
                 "n_primero": int(c["n"][ok].min()), "n_ultimo": int(c["n"][ok].max()),
                 "periodo_ms": estad(c["periodo_us"][ok] / 1000)}
            for k in CAMPOS[pref][2:]:
                if k.endswith("_us"):
                    r[k] = estad(c[k][ok])
            r["suma_etapas_ms"] = float(sum(r[k]["media"] for k in CAMPOS[pref][2:] if k.endswith("_us")) / 1000)
            if pref == "MED":
                r["ciclos_con_alarma"] = int((c["alarma"][ok] == 1).sum())
                r["inferencia_us_sin_alarma"] = estad(c["inferencia_us"][ok & (c["alarma"] == 0)])
                if estab is not None:
                    r["ciclo_fin_estabilizacion"] = estab
                    r["inferencia_us_antes_estabilizacion"] = estad(c["inferencia_us"][ok & (c["n"] < estab)])
                    r["inferencia_us_despues_estabilizacion"] = estad(c["inferencia_us"][ok & (c["n"] >= estab)])
            res["deteccion" if pref == "MED" else "registro"] = r
    # Intervalos entre registros de las campañas (marcas de tiempo del servidor, resolución de 1 s)
    res["intervalos_campanas"] = {}
    for camp in datos.CAMPANAS:
        d = datos.cargar(camp).index.to_series().diff().dt.total_seconds().dropna().round()
        sin_cortes = d[d <= 10]
        media = float(sin_cortes.mean())
        perdida = (d >= np.floor(2 * media)) & (d <= np.ceil(2 * media))   # intervalo del doble: un mensaje perdido
        res["intervalos_campanas"][camp] = {
            "media_s": float(d.mean()), "media_sin_cortes_s": media, "cortes_mayores_10s": int((d > 10).sum()),
            "conteo": {str(int(k)): int(v) for k, v in d[d <= 10].value_counts().sort_index().items()},
            "intervalos_de_un_mensaje_perdido": int(perdida.sum())}
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "tiempos_firmware.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    for k, r in res.items():
        if k == "intervalos_campanas":
            for camp, v in r.items():
                print(f"{camp}: intervalo medio {v['media_s']:.3f} s ({v['media_sin_cortes_s']:.3f} s sin cortes), "
                      f"{v['intervalos_de_un_mensaje_perdido']} intervalos de un mensaje perdido, conteo {v['conteo']}")
            continue
        p = r["periodo_ms"]
        print(f"{k}: {r['ciclos']} ciclos | período {p['media']:.2f} ± {p['de']:.2f} ms "
              f"(mín {p['min']:.2f}, p95 {p['p95']:.2f}, máx {p['max']:.2f})")
        for e in [x for x in r if x.endswith("_us") and isinstance(r[x], dict)]:
            s = r[e]
            print(f"   {e}: media {s['media']:.1f} µs, mín {s['min']:.0f}, p95 {s['p95']:.0f}, máx {s['max']:.0f}")
        print(f"   suma de las etapas: {r['suma_etapas_ms']:.2f} ms")
