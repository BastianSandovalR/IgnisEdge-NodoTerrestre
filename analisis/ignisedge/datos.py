"""Carga de los registros crudos y etiquetas de las quemas controladas."""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
CRUDOS = RAIZ / "datos" / "crudos"

CAMPANAS = {
    "agosto": CRUDOS / "dataset_curanilahue_baseline.csv",
    "septiembre": CRUDOS / "dataset_Curanilahue_baseline_v2_oficial.csv",
}

# Ventanas de quema (verdad de terreno). Se obtuvieron de la bitácora de terreno y sus límites se
# ajustaron inspeccionando la resistencia de gas y su varianza (notebook memoria_oficial_v1.ipynb).
# Las horas de septiembre ya incluyen la corrección del salto horario del 06/09/2026.
QUEMAS = {
    "agosto": [
        ("2026-08-22 13:17:46", "2026-08-22 13:25:24"),
        ("2026-08-22 21:13:50", "2026-08-22 21:19:18"),
    ],
    "septiembre": [
        ("2026-09-04 14:38:30", "2026-09-04 14:47:30"),
        ("2026-09-04 20:51:00", "2026-09-04 20:58:00"),
        ("2026-09-05 13:23:00", "2026-09-05 13:28:00"),
        ("2026-09-06 00:11:00", "2026-09-06 00:14:00"),
        ("2026-09-06 12:06:00", "2026-09-06 12:10:00"),
    ],
}

# Perturbación no asociada a fuego registrada en la bitácora (encendido de un vehículo).
PERTURBACIONES = {"septiembre": [("2026-09-04 10:35:00", "2026-09-04 10:45:00")]}


def cargar(campana: str) -> pd.DataFrame:
    """Lee un registro crudo, lo ordena y corrige el salto horario (cambio de hora) si existe."""
    df = pd.read_csv(CAMPANAS[campana])
    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    df = df.sort_values("Timestamp").reset_index(drop=True)
    saltos = df["Timestamp"].diff()
    if saltos.max() > pd.Timedelta(minutes=50):
        j = saltos.idxmax()
        df.loc[j:, "Timestamp"] -= pd.Timedelta(hours=1)
    return df.set_index("Timestamp")


def etiquetar(df: pd.DataFrame, campana: str) -> pd.DataFrame:
    """Agrega la columna Humo_Real (1 dentro de una ventana de quema, 0 en otro caso)."""
    df = df.copy()
    df["Humo_Real"] = 0
    for a, b in QUEMAS[campana]:
        df.loc[a:b, "Humo_Real"] = 1
    return df
