# Datos

Registros obtenidos con el modo de registro (nodo `sensor_recoleccion` → LoRa → nodo
`pasarela_recoleccion` → USB → `servidor/logger_ignisedge.py`).

| Archivo | Lugar | Período | Registros | Quemas |
|---|---|---|---|---|
| `crudos/dataset_curanilahue_baseline.csv` | Curanilahue (entorno semicontrolado) | 21/08/2026 20:20 a 23/08/2026 16:25 (44,1 h) | 92.036 | 2 |
| `crudos/dataset_Curanilahue_baseline_v2_oficial.csv` | Curanilahue (entorno semicontrolado) | 03/09/2026 23:12 a 06/09/2026 15:18 (64,1 h) | 97.620 | 5 |
| `crudos/dataset_Concepcion_baseline_test.csv` | Concepción (entorno universitario) | 03/09/2026, 3 min | 58 | 0 |

Columnas: `Timestamp` (hora local del servidor, resolución de 1 s), `Temperatura_C`, `Humedad_%`,
`Presion_hPa` y `Resistencia_Gas_Ohms` (calefactor a 320 °C durante 150 ms).

Notas:

- El período nominal del firmware es 1,5 s, pero el intervalo medio entre registros fue 1,72 s
  (agosto) y 2,36 s (septiembre). Los mensajes no están numerados.
- El archivo de septiembre tiene un salto de una hora por el inicio del horario de verano
  (06/09/2026); `analisis/ignisedge/datos.py` lo corrige al cargarlo.
- Las ventanas de las quemas y la perturbación del vehículo (04/09/2026 10:35 a 10:45) están en
  `analisis/ignisedge/datos.py`. Provienen de la bitácora de terreno, con límites ajustados
  inspeccionando la resistencia de gas y su varianza.
- El archivo de Concepción conserva solo los primeros minutos de la prueba de control negativo.
