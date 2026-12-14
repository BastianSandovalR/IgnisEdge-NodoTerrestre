"""Lógica de decisión del firmware del nodo sensor (Ecuación 2.13 de la memoria):
    - período de estabilización inicial de 15 min sin alarmas;
    - filtro asimétrico: solo cuenta una anomalía si la resistencia de gas está disminuyendo;
    - integrador con fuga: +U por observación anómala, -V en otro caso, con piso en cero;
    - alarma (y transmisión LoRa en el firmware) mientras el acumulador sea >= B_UMBRAL."""
import numpy as np
import pandas as pd

U, V, B_UMBRAL = 1.5, 0.2, 25.0
ESTABILIZACION = pd.Timedelta(minutes=15)


def integrar(indice: pd.DatetimeIndex, anomalia, delta_gas, u=U, v=V, b_umbral=B_UMBRAL,
             asimetrico=True, estabilizacion=ESTABILIZACION, tope=None, activo=None):
    anomalia = np.asarray(anomalia, dtype=bool)
    if asimetrico:
        anomalia = anomalia & (np.asarray(delta_gas) < 0)
    if activo is None:
        activo = np.asarray(indice >= indice[0] + estabilizacion)
    b = 0.0
    hist = np.empty(len(anomalia))
    for i, (a, act) in enumerate(zip(anomalia, activo)):
        if not act:
            b = 0.0
        elif a:
            b = b + u if tope is None else min(b + u, tope)
        else:
            b = max(0.0, b - v)
        hist[i] = b
    acumulador = pd.Series(hist, index=indice)
    return acumulador, acumulador >= b_umbral


def transmisiones_por_cambio(alarma: pd.Series, recordatorio=pd.Timedelta(seconds=60)):
    """Política alternativa (no implementada en el firmware evaluado): transmitir al entrar en
    alarma y luego, mientras dure, un recordatorio cada `recordatorio`."""
    n, ultimo, prev = 0, None, False
    for t, a in alarma.items():
        if a and (not prev or (ultimo is not None and t - ultimo >= recordatorio)):
            n += 1
            ultimo = t
        prev = a
    return n
