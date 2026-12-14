"""Entrena el detector de Mahalanobis con el aire limpio de la campaña de septiembre, genera el
encabezado C con sus parámetros y lo compara con el que usa el firmware.

Uso:  python analisis/01_exportar_modelo.py [--escribir]
      --escribir  sobrescribe firmware/src/sensor_inferencia/mahalanobis_model.h
"""
import re
import sys

import numpy as np

from ignisedge import caracteristicas, datos
from ignisedge.detectores import Mahalanobis

FIRMWARE_H = datos.RAIZ / "firmware" / "src" / "sensor_inferencia" / "mahalanobis_model.h"


def encabezado(m: Mahalanobis) -> str:
    f = lambda v, d=6: ", ".join(f"{x:.{d}f}" for x in v)
    filas = "\n".join("    {" + f(r) + "}," for r in m.inv_cov)
    return f"""/* ===================================================================
 * ARCHIVO: model_mahalanobis.h
 * PROYECTO: IgnisEdge
 * DESCRIPCIÓN: Parámetros estáticos exportados desde Python
 * =================================================================== */

// 1. Parámetros del StandardScaler (Media y Desviación Estándar)
const float scaler_mean[5] = {{{f(m.scaler.mean_)}}};
const float scaler_std[5]  = {{{f(m.scaler.scale_)}}};

// 2. Vector de Medias del modelo Mahalanobis (mu)
const float mu_mahal[5] = {{{f(m.mu, 8)}}};

// 3. Matriz de Covarianza Inversa (5x5)
const float inv_cov_matrix[5][5] = {{
{filas}
}};

// 4. Umbral de Detección (99.5% Confianza)
const float UMBRAL_MAHALANOBIS = {m.umbral:.4f};
"""


def numeros(texto):
    return np.array([float(x) for x in re.findall(r"-?\d+\.\d+", texto)])


if __name__ == "__main__":
    df = caracteristicas.calcular(datos.etiquetar(datos.cargar("septiembre"), "septiembre"))
    X = df.loc[df["Humo_Real"] == 0, caracteristicas.COLUMNAS].values
    m = Mahalanobis().ajustar(X)
    nuevo = encabezado(m)
    actual = FIRMWARE_H.read_text(encoding="utf-8")
    a, b = numeros(nuevo), numeros(actual)
    rel = np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-6)) if a.shape == b.shape else np.inf
    print(f"Observaciones normales de entrenamiento: {len(X)}")
    print(f"Umbral (percentil 99,5): {m.umbral:.4f}")
    print(f"Diferencia relativa máxima con el encabezado del firmware: {rel:.2e}")
    if "--escribir" in sys.argv:
        FIRMWARE_H.write_text(nuevo, encoding="utf-8")
        print(f"Encabezado escrito en {FIRMWARE_H}")
