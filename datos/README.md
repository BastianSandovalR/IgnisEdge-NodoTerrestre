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
  (agosto) y 2,36 s (septiembre). Los mensajes no están numerados. En septiembre solo hay intervalos
  de 2 y 3 s (y dos de 5 s), es decir, un ciclo constante de unos 2,36 s sin pérdidas apreciables; la
  medición de `mediciones/` muestra que el ciclo se alarga porque la biblioteca del sensor espera el
  doble de la duración de cada lectura (memoria, Secciones 3.5.1 y 3.7.2). En agosto se usó una versión
  anterior, `firmware/src/sensor_recoleccion_agosto` (sin lectura en sombra y con `delay(1000)`), cuyo ciclo
  de unos 1,68 s explica el intervalo de esa campaña fuera de los cortes.
- El archivo de septiembre tiene un salto de una hora por el inicio del horario de verano
  (06/09/2026); `analisis/ignisedge/datos.py` lo corrige al cargarlo.
- Las ventanas de las quemas y la perturbación del vehículo (04/09/2026 10:35 a 10:45) están en
  `analisis/ignisedge/datos.py`. Provienen de la bitácora de terreno, con límites ajustados
  inspeccionando la resistencia de gas y su varianza.
- El archivo de Concepción conserva solo los primeros minutos de la prueba de control negativo.

## Mediciones de tiempos en el nodo

| Archivo | Programa | Fecha | Ciclos |
|---|---|---|---|
| `mediciones/medicion_inferencia_2026-12-25.log` | `sensor_inferencia_medicion` | 25/12/2026, unos 15 min | 343 (se descarta el primero) |
| `mediciones/medicion_registro_2026-12-25.log` | `sensor_recoleccion_medicion` | 25/12/2026, unos 12 min | 301 (el primero no tiene período) |

Salida del monitor serie (`pio device monitor -f log2file`), con una línea `MED` (detección) o `MEDR`
(registro) por ciclo y un resumen `RES` o `RESR` cada 100 ciclos. El ciclo del programa de registro dura
2,363 s, igual que el intervalo medio de la campaña de septiembre. En el registro de detección, el primer ciclo coincidió con la conexión del monitor y dura 2,0 s más
que los demás; `analisis/08_tiempos_firmware.py` lo descarta. La última línea quedó incompleta al
detener el monitor y se ignora. Desde el ciclo 331 el tiempo de inferencia aumenta unos 3 µs porque
termina la estabilización de 15 min y el integrador empieza a aplicar la regla de decisión.
