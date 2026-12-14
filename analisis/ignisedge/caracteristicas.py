"""Características del detector. Reproducen exactamente el cálculo del firmware del nodo sensor
(firmware/src/sensor_inferencia/main.cpp): EMA con alfa 0,01 (temperatura y humedad) y 0,1 (gas),
diferencias respecto de 10 muestras atrás y varianza muestral de una ventana de 10 valores de Gas_EMA."""
import pandas as pd

COLUMNAS = ["Gas_EMA", "Delta_Temp", "Delta_Hum", "Delta_Gas_%", "Varianza_Gas"]
COLUMNAS_RELATIVAS = ["Delta_Temp", "Delta_Hum", "Delta_Gas_%", "Varianza_Rel", "Gas_Rel"]

ALFA_TH = 0.01
ALFA_GAS = 0.10
K = 10            # muestras hacia atrás para las diferencias y tamaño de la ventana de varianza
ALFA_R0 = 0.001   # línea base lenta para la variante relativa (memoria efectiva ~1000 muestras)


def calcular(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Temp_EMA"] = df["Temperatura_C"].ewm(alpha=ALFA_TH, adjust=False).mean()
    df["Hum_EMA"] = df["Humedad_%"].ewm(alpha=ALFA_TH, adjust=False).mean()
    df["Gas_EMA"] = df["Resistencia_Gas_Ohms"].ewm(alpha=ALFA_GAS, adjust=False).mean()
    df["Delta_Temp"] = df["Temp_EMA"] - df["Temp_EMA"].shift(K)
    df["Delta_Hum"] = df["Hum_EMA"] - df["Hum_EMA"].shift(K)
    df["Delta_Gas_%"] = (df["Gas_EMA"] - df["Gas_EMA"].shift(K)) / df["Gas_EMA"].shift(K) * 100
    df["Varianza_Gas"] = df["Gas_EMA"].rolling(window=K).var()
    # Variante relativa (no implementada en el firmware evaluado): el nivel del gas se expresa
    # respecto de una línea base lenta R0 y la varianza se normaliza por el cuadrado del nivel.
    r0 = df["Resistencia_Gas_Ohms"].ewm(alpha=ALFA_R0, adjust=False).mean()
    df["Gas_Rel"] = df["Gas_EMA"] / r0
    df["Varianza_Rel"] = df["Varianza_Gas"] / df["Gas_EMA"] ** 2
    return df.dropna()
