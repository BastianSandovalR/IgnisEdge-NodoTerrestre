"""Estadísticas descriptivas de los registros, de las quemas y del enlace LoRa (Capítulo 4).

Uso:  python analisis/03_estadisticas.py      (escribe resultados/estadisticas.json)"""
import json

import numpy as np
import pandas as pd

from ignisedge import caracteristicas as C
from ignisedge import datos, lora

SALIDA = datos.RAIZ / "analisis" / "resultados"

if __name__ == "__main__":
    est = {"campanas": {}, "quemas": [], "lora": {}}
    for c in ("agosto", "septiembre"):
        crudo = datos.cargar(c)
        f = C.calcular(datos.etiquetar(crudo, c))
        dt = crudo.index.to_series().diff().dt.total_seconds()
        dt = dt[dt < 600]
        normal = f[f["Humo_Real"] == 0]
        horaria = normal["Resistencia_Gas_Ohms"].groupby(normal.index.floor("h")).median()
        est["campanas"][c] = {
            "inicio": str(crudo.index[0]), "fin": str(crudo.index[-1]),
            "horas": (crudo.index[-1] - crudo.index[0]).total_seconds() / 3600,
            "registros": int(len(crudo)), "intervalo_medio_s": float(dt.mean()),
            "huecos_mayores_10s": int((dt > 10).sum()),
            "gas_mediana": float(normal["Resistencia_Gas_Ohms"].median()),
            "gas_p5": float(normal["Resistencia_Gas_Ohms"].quantile(0.05)),
            "gas_p95": float(normal["Resistencia_Gas_Ohms"].quantile(0.95)),
            "gas_mediana_horaria_min": float(horaria.min()), "gas_mediana_horaria_max": float(horaria.max()),
            "temp_min": float(crudo["Temperatura_C"].min()), "temp_max": float(crudo["Temperatura_C"].max()),
            "hum_min": float(crudo["Humedad_%"].min()), "hum_max": float(crudo["Humedad_%"].max()),
            "corr_gas_hum": float(normal["Resistencia_Gas_Ohms"].corr(normal["Humedad_%"])),
            "corr_gas_temp": float(normal["Resistencia_Gas_Ohms"].corr(normal["Temperatura_C"])),
            "quemas": len(datos.QUEMAS[c]),
        }
        for a, b in datos.QUEMAS[c]:
            a, b = pd.Timestamp(a), pd.Timestamp(b)
            previo = f.loc[a - pd.Timedelta(minutes=5):a, "Gas_EMA"].median()
            minimo = f.loc[a:b, "Gas_EMA"].min()
            est["quemas"].append({
                "campana": c, "inicio": str(a), "fin": str(b), "duracion_min": (b - a).total_seconds() / 60,
                "gas_previo": float(previo), "gas_minimo": float(minimo), "caida_pct": float(100 * (1 - minimo / previo)),
                "delta_temp_max": float(f.loc[a:b, "Temperatura_C"].max() - f.loc[a - pd.Timedelta(minutes=5):a, "Temperatura_C"].median()),
            })
    # Enlace LoRa: configuración por defecto de RadioLib usada por el firmware
    lect = "12.06,56.40,1012.85,126669.00"          # lectura cruda típica del firmware de registro
    alerta = "NODO_01,ALERTA,25.3,98765"             # mensaje de alerta típico
    t_lect, t_alerta = lora.tiempo_en_aire(len(lect)), lora.tiempo_en_aire(len(alerta))
    g1 = t_lect / 1.5                                # ocupación de un nodo que transmite cada 1,5 s
    est["lora"] = {
        "bytes_lectura": len(lect), "bytes_alerta": len(alerta),
        "toa_lectura_ms": 1000 * t_lect, "toa_alerta_ms": 1000 * t_alerta,
        "ocupacion_un_nodo": g1,
        "nodos_para_g_0_5": 0.5 / g1,
        "rendimiento_vs_nodos": {n: lora.rendimiento_aloha(g1 * n) for n in range(1, 11)},
        "exito_un_paquete_vs_nodos": {n: float(np.exp(-2 * g1 * (n - 1))) for n in range(1, 11)},
    }
    json.dump(est, open(SALIDA / "estadisticas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(est["campanas"], indent=1, ensure_ascii=False))
    for q in est["quemas"]:
        print(q)
    print({k: v for k, v in est["lora"].items() if not isinstance(v, dict)})
