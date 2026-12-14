"""Servidor de monitoreo, modo de detección.

Lee por USB las líneas JSON que entrega el gateway (programa pasarela_inferencia), por ejemplo
    {"nodo":"NODO_01", "evento":"INCENDIO", "bucket":25.3, "gas_ohms":98765}
y las guarda con su marca de tiempo en un archivo CSV. Sirve para la prueba de extremo a extremo
pendiente (Sección 5.2 de la memoria): con la hora de inicio de una quema y la hora de la primera
alerta recibida se obtiene la latencia real del sistema completo.

Uso:  python servidor/monitor_alertas.py --puerto /dev/ttyACM0 --archivo alertas.csv
"""
import argparse
import csv
import json
import os
from datetime import datetime

import serial


def main(puerto, baudios, nombre_archivo):
    nuevo = not os.path.isfile(nombre_archivo)
    with serial.Serial(puerto, baudios, timeout=2) as ser, open(nombre_archivo, "a", newline="") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["Timestamp", "nodo", "evento", "bucket", "gas_ohms", "linea"])
        print(f"[*] Escuchando {puerto}; alertas en {nombre_archivo} (Ctrl+C para detener)")
        while True:
            linea = ser.readline().decode("utf-8", errors="ignore").strip()
            if not linea:
                continue
            ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                d = json.loads(linea)
            except json.JSONDecodeError:
                print(f"[DEBUG] {linea}")
                continue
            w.writerow([ahora, d.get("nodo"), d.get("evento"), d.get("bucket"), d.get("gas_ohms"), linea])
            f.flush()
            os.fsync(f.fileno())
            print(f"{ahora}  {linea}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puerto", default="/dev/ttyACM0")
    ap.add_argument("--baudios", type=int, default=115200)
    ap.add_argument("--archivo", default="alertas.csv")
    a = ap.parse_args()
    try:
        main(a.puerto, a.baudios, a.archivo)
    except KeyboardInterrupt:
        print("\n[*] Monitoreo detenido.")
