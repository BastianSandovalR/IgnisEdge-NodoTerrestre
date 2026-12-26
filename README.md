# IgnisEdge: capa terrestre (nodo sensor y gateway)

Detección embebida de anomalías en sensores de gas MOX para la alerta temprana de incendios
forestales mediante nodos LoRa. Repositorio de la memoria de título de Bastian Sandoval Reyes
(Ingeniería en Informática, Universidad Técnica Federico Santa María, sede Concepción;
profesor guía: Jorge Portilla).

IgnisEdge combina dos tipos de sensores complementarios: una red terrestre de nodos con sensores de
gas y drones equipados con cámara térmica. Este repositorio contiene la capa terrestre:

- **Nodo sensor**: Heltec WiFi LoRa 32 V4 (ESP32-S3 + SX1262) con un Bosch BME688. Calcula cinco
  características de las señales, evalúa la distancia de Mahalanobis y una lógica de decisión
  (filtro asimétrico + integrador con fuga) y transmite por LoRa **solo las alertas**.
- **Gateway**: recibe las alertas por LoRa y las entrega en formato JSON por USB.
- **Servidor de monitoreo**: programas en Python que registran lo que entrega el gateway.

## Estructura

| Carpeta | Contenido |
|---|---|
| `firmware/` | Proyecto PlatformIO con los cuatro programas, sus versiones con medición de tiempos y las versiones de bibliotecas fijadas. |
| `firmware/src/sensor_inferencia/` | Nodo sensor con el detector (`mahalanobis_model.h` contiene el modelo). |
| `firmware/src/pasarela_inferencia/` | Gateway del modo de detección (salida JSON). |
| `firmware/src/sensor_recoleccion/` | Nodo sensor del modo de registro (transmite cada lectura cruda). |
| `firmware/src/sensor_recoleccion_agosto/` | Versión anterior del programa de registro, usada en la campaña de agosto (sin lectura en sombra). Solo como registro. |
| `firmware/src/pasarela_recoleccion/` | Gateway del modo de registro. |
| `firmware/src/*_medicion/` | Copias de los programas del nodo sensor que miden con `micros()` el período del ciclo y el tiempo de cada etapa, sin cambiar su lógica. |
| `datos/crudos/` | Registros CSV de las campañas (ver `datos/README.md`). |
| `analisis/ignisedge/` | Paquete Python: datos y etiquetas, características, detectores, lógica de decisión, métricas y tiempo en el aire LoRa. |
| `analisis/01..08_*.py` | Programas que generan el modelo, las tablas y las figuras de la memoria. |
| `analisis/resultados/`, `analisis/figuras/` | Resultados y figuras ya generados. |
| `pruebas/sil/` | Prueba *software-in-the-loop*: compila el firmware real en el computador y lo compara con Python. |
| `servidor/` | `logger_ignisedge.py` (modo de registro) y `monitor_alertas.py` (modo de detección). |
| `notebooks/` | Cuaderno de desarrollo original. |

## Firmware

Requiere [PlatformIO](https://platformio.org).

```bash
cd firmware
pio run -e sensor_inferencia -t upload      # nodo sensor con detector
pio run -e pasarela_inferencia -t upload    # gateway (alertas en JSON)
pio run -e sensor_inferencia_medicion -t upload   # nodo sensor con detector y medición de tiempos (micros())
pio device monitor -b 115200
```

Conexiones del BME688: SDA → GPIO 4, SCL → GPIO 5, 3,3 V y GND (dirección I²C 0x76).
La pantalla OLED y el SX1262 vienen integrados en la placa.

Uso de memoria (`pio run`, espressif32 8.0.0 con Arduino-ESP32 3.3.12):

| Programa | RAM | Flash |
|---|---|---|
| `sensor_inferencia` | 24.744 B (7,6%) | 335.236 B (10,0%) |
| `sensor_recoleccion` | 24.584 B (7,5%) | 333.752 B (10,0%) |
| `pasarela_inferencia` | 24.432 B (7,5%) | 326.112 B (9,8%) |
| `pasarela_recoleccion` | 24.432 B (7,5%) | 324.944 B (9,7%) |

## Reproducir los resultados de la memoria

```bash
pip install -r requirements.txt
python analisis/01_exportar_modelo.py   # reproduce firmware/src/sensor_inferencia/mahalanobis_model.h
python analisis/02_evaluar.py           # protocolos P1-P3, cinco detectores y variantes (Tablas 4.4 y 4.6 a 4.8)
python analisis/03_estadisticas.py      # estadísticas de las campañas, quemas y enlace LoRa (Tablas 4.2, 4.3 y 4.13)
python analisis/04_figuras.py           # Figuras 4.1 a 4.5
python analisis/05_diagramas.py         # Figuras 3.1, 3.2 y 3.5 (requiere Graphviz: comando dot)
python analisis/06_analisis_complementario.py  # cortes, presión, correlación, sensibilidad y ablación (Tablas 3.5, 4.9 y 4.10)
python analisis/07_duracion_alarmas.py         # duración de la alarma por quema y efecto de acotar el acumulador (Tabla 4.5)
python analisis/08_tiempos_firmware.py --estabilizacion=331 datos/mediciones/medicion_inferencia_2026-12-25.log \
       datos/mediciones/medicion_registro_2026-12-25.log
                                        # período del ciclo, tiempo de inferencia e intervalos de las campañas (Tabla 3.7)
python pruebas/sil/comparar.py          # verificación SIL (requiere g++); termina con error si la concordancia < 99,9 %
```

## Resultados principales (modelo del firmware)

| Protocolo | Quemas detectadas | Latencias | Falsas alarmas |
|---|---|---|---|
| P1: ajuste y evaluación con septiembre (64,1 h) | 5/5 | 35 a 104 s | 1 (encendido de un vehículo, 4 s) |
| P2: ajuste con septiembre, evaluación con agosto (44,1 h) | 2/2 | 30 y 57 s | 0 |
| P3: ajuste con agosto, evaluación con septiembre (64,1 h) | 4/5 | 26 a 78 s | 11 |

- Con transmisión solo de alertas, los mensajes bajan de 97.610 a 2.941 en la campaña de
  septiembre (−97%); con transmisión por cambio de estado bajarían a 118.
- La variante con nivel relativo a una línea base lenta (R/R0) detecta 5/5 en P3 con 5 falsas
  alarmas (17 min en alarma frente a 593 min del modelo actual). Aún no está en el firmware.
- La prueba SIL muestra 99,998% y 99,999% de concordancia entre el firmware y Python.

## Limitaciones y trabajo pendiente

- El firmware usa `radio.begin(915.0)`: con 125 kHz de ancho de banda, parte del canal queda bajo
  915 MHz, el límite inferior de la banda autorizada en Chile. Conviene usar un canal AU915-928
  (desde 915,2 MHz) y detección de actividad en el canal.
- El nodo transmite una alerta en cada ciclo mientras dura la alarma; se recomienda transmitir solo
  al cambiar de estado y limitar el acumulador.
- El tiempo de inferencia y el consumo de energía no se han medido en el hardware.
- Falta una prueba de extremo a extremo con quemas y el firmware de detección en operación
  (usar `servidor/monitor_alertas.py`).

## Licencia

MIT (ver `LICENSE`).
