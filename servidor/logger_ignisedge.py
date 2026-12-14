"""Servidor de monitoreo, modo de registro.

Lee por USB las lecturas crudas que reenvía el gateway (programa pasarela_recoleccion),
agrega la marca de tiempo del computador y las guarda en un archivo CSV. Es el programa con que
se registraron las campañas de Curanilahue (Sección 3.4.1 de la memoria).

Uso:  python servidor/logger_ignisedge.py --puerto /dev/ttyACM0 --archivo datos/crudos/nuevo.csv
"""
import argparse
import csv
import os
import time
from datetime import datetime

import serial


def iniciar_logger(puerto, baudios, nombre_archivo):
    try:
        ser = serial.Serial(puerto, baudios, timeout=2)
        print(f"[*] Conectado a la placa en {puerto}")
        archivo_existe = os.path.isfile(nombre_archivo)
        # mode='a' agrega al final sin sobrescribir lo anterior
        with open(nombre_archivo, mode="a", newline="") as archivo:
            writer = csv.writer(archivo)
            if not archivo_existe:
                writer.writerow(["Timestamp", "Temperatura_C", "Humedad_%", "Presion_hPa", "Resistencia_Gas_Ohms"])
                print("[*] Archivo nuevo creado con encabezados.")
            else:
                print("[*] Archivo existente: se continúa agregando filas.")
            print(f"[*] Guardando datos en {nombre_archivo} (Ctrl+C para detener)\n")
            while True:
                if ser.in_waiting > 0:
                    # errors='ignore' por si llega algún byte corrupto
                    linea = ser.readline().decode("utf-8", errors="ignore").strip()
                    if "Temperatura" in linea or not linea:
                        continue
                    campos = linea.split(",")
                    if len(campos) == 4:  # temperatura, humedad, presión y resistencia de gas
                        fila = [datetime.now().strftime("%Y-%m-%d %H:%M:%S")] + campos
                        writer.writerow(fila)
                        archivo.flush()             # pasa los datos al sistema operativo
                        os.fsync(archivo.fileno())  # y al disco
                        print(f"Guardado: {fila}")
                    else:
                        print(f"[DEBUG] Línea descartada por formato: {linea}")
                time.sleep(0.01)
    except serial.SerialException as e:
        print(f"[!] Error de conexión: {e}")
        print("Revisa el puerto y que el monitor serie de PlatformIO no esté abierto.")
    except KeyboardInterrupt:
        print("\n[*] Registro detenido. El archivo queda intacto.")
    finally:
        if "ser" in locals() and ser.is_open:
            ser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puerto", default="/dev/ttyACM0")
    ap.add_argument("--baudios", type=int, default=115200)
    ap.add_argument("--archivo", default="dataset_Curanilahue_baseline_v2_oficial.csv")
    a = ap.parse_args()
    iniciar_logger(a.puerto, a.baudios, a.archivo)
