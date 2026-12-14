"""Métricas por observación y por evento (Tabla 2.2 de la memoria).

Definición de episodio de alarma: secuencia de observaciones con alarma activa; dos secuencias
separadas por menos de 10 min se consideran un mismo episodio. Lo que decide si un episodio es
verdadero es su inicio: si comienza entre TOLERANCIA antes del inicio etiquetado de una quema y
MARGEN después de su fin, corresponde a esa quema (la etiqueta es aproximada y la alarma puede
reactivarse con el humo residual); en otro caso es una falsa alarma. Una quema se considera
detectada si algún episodio comienza entre TOLERANCIA antes de su inicio y su fin; si la alarma
ya estaba activa desde antes por una falsa alarma, la quema no se cuenta como detectada."""
import numpy as np
import pandas as pd

UNION = pd.Timedelta(minutes=10)
MARGEN = pd.Timedelta(minutes=10)
TOLERANCIA = pd.Timedelta(minutes=2)


def por_observacion(y, a):
    y, a = np.asarray(y, bool), np.asarray(a, bool)
    vp, fp = int((a & y).sum()), int((a & ~y).sum())
    fn, vn = int((~a & y).sum()), int((~a & ~y).sum())
    p = vp / (vp + fp) if vp + fp else 0.0
    e = vp / (vp + fn) if vp + fn else 0.0
    return {"precision": p, "exhaustividad": e, "f1": 2 * p * e / (p + e) if p + e else 0.0,
            "tfp": fp / (fp + vn) if fp + vn else 0.0}


def episodios(alarma: pd.Series):
    t = alarma.index[alarma.values]
    if len(t) == 0:
        return []
    eps, ini, fin = [], t[0], t[0]
    for x in t[1:]:
        if x - fin > UNION:
            eps.append((ini, fin))
            ini = x
        fin = x
    eps.append((ini, fin))
    return eps


def por_evento(alarma: pd.Series, quemas):
    eps = episodios(alarma)
    q = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in quemas]
    lat, det = [], 0
    for a, b in q:
        inicios = [e[0] for e in eps if a - TOLERANCIA <= e[0] <= b]
        if inicios:
            det += 1
            lat.append((min(inicios) - a).total_seconds())
        else:
            lat.append(np.nan)
    falsas = [e for e in eps if not any(a - TOLERANCIA <= e[0] <= b + MARGEN for a, b in q)]
    horas = (alarma.index[-1] - alarma.index[0]).total_seconds() / 3600
    return {"detectadas": det, "eventos": len(quemas), "latencias_s": lat,
            "falsas_alarmas": len(falsas), "horas": horas, "fa_por_hora": len(falsas) / horas,
            "minutos_falsa_alarma": float(sum((f - i).total_seconds() for i, f in falsas) / 60),
            "episodios_falsos": falsas}
