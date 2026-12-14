"""Tiempo en el aire de un paquete LoRa (Ecuaciones 2.2 a 2.4 de la memoria).
Valores por defecto: configuración que usa RadioLib en SX1262::begin() cuando solo se indica la
frecuencia, como en el firmware (SF 9, BW 125 kHz, CR 4/7, preámbulo de 8 símbolos, CRC activo,
encabezado explícito)."""
import math


def tiempo_en_aire(pl, sf=9, bw=125e3, cr=3, n_pre=8, crc=1, ih=0):
    de = 1 if (bw == 125e3 and sf >= 11) else 0
    ts = 2 ** sf / bw
    n_carga = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16 * crc - 20 * ih) / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return (n_pre + 4.25 + n_carga) * ts


def rendimiento_aloha(g):
    return g * math.exp(-2 * g)
