"""Compara, ciclo a ciclo, la salida del firmware compilado en el computador (sil) con la
implementación de referencia en Python (analisis/ignisedge), sobre las dos campañas.

Uso:  python pruebas/sil/comparar.py        (compila sil si no existe)
Sale con código 1 si la concordancia de las decisiones de transmisión es menor que 99,9 %."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "analisis"))
from ignisedge import caracteristicas as C, decision  # noqa: E402
from ignisedge.datos import CAMPANAS  # noqa: E402

UMBRAL = 7.7440
MEDIA = np.array([175145.825591, 0.000960, -0.003926, 0.109077, 675996.374955])
DESV = np.array([39444.929155, 0.021481, 0.069373, 2.228910, 3797319.456456])
INV = np.array([[1.029842, 0.150801, 0.168383, 0.118290, -0.027166],
                [0.150801, 1.408484, 0.763899, 0.273034, 0.024199],
                [0.168383, 0.763899, 1.468874, 0.360645, 0.102129],
                [0.118290, 0.273034, 0.360645, 1.101538, 0.046126],
                [-0.027166, 0.024199, 0.102129, 0.046126, 1.009964]])


def compilar():
    exe = AQUI / "sil"
    subprocess.run(["g++", "-std=c++17", "-O2", "-I", str(AQUI / "stubs"), str(AQUI / "sil_main.cpp"),
                    "-o", str(exe)], check=True)
    return exe


def referencia(csv, millis):
    crudo = pd.read_csv(csv)                       # mismo orden de filas que recibe el firmware
    crudo.index = pd.RangeIndex(len(crudo))
    f = C.calcular(crudo)                           # descarta las 10 primeras filas, como el firmware
    D = (f[C.COLUMNAS].values - MEDIA) / DESV
    d = np.sqrt(np.sum(D @ INV * D, axis=1))
    t = pd.to_datetime(millis[f.index], unit="ms")
    acum, alarma = decision.integrar(pd.DatetimeIndex(t), d > UMBRAL, f["Delta_Gas_%"].values,
                                     activo=millis[f.index] >= 15 * 60 * 1000)
    return f.index, d, acum.values, alarma.values


if __name__ == "__main__":
    exe = compilar()
    ok = True
    for nombre, csv in CAMPANAS.items():
        salida = AQUI / f"salida_{nombre}.csv"
        subprocess.run([str(exe), str(csv), str(salida)], check=True, capture_output=True)
        fw = pd.read_csv(salida)
        idx, d, acum, alarma = referencia(csv, fw["millis"].values)
        fw = fw.iloc[idx]
        err_d = np.nanmax(np.abs(fw["distancia"].values - d) / np.maximum(d, 1e-9))
        err_b = np.max(np.abs(fw["acumulador"].values - acum))
        tx_fw = fw["transmision"].values > 0
        conc = np.mean(tx_fw == alarma)
        print(f"{nombre:>10}: ciclos {len(fw)}, error relativo máx. de la distancia {err_d:.2e}, "
              f"diferencia máx. del acumulador {err_b:.3f}, transmisiones firmware {tx_fw.sum()} / "
              f"referencia {alarma.sum()}, concordancia {100 * conc:.4f} %")
        ok &= conc >= 0.999
    sys.exit(0 if ok else 1)
