// Prueba software-in-the-loop del nodo sensor.
// Compila el archivo real del firmware (firmware/src/sensor_inferencia/main.cpp) junto con
// sustitutos del hardware, le entrega las filas de un registro CSV y escribe, para cada ciclo,
// la distancia de Mahalanobis, el acumulador y si el nodo transmitió una alerta.
//
// Uso: ./sil <registro.csv> <salida.csv>
// El reloj simulado avanza exactamente 1,5 s por ciclo (el período nominal del firmware).
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>

#include "Arduino.h"
#include "Wire.h"
#include "Adafruit_BME680.h"
#include "Adafruit_SSD1306.h"
#include "RadioLib.h"

namespace sil {
unsigned long reloj_ms = 0;
std::vector<Fila> filas;
size_t siguiente = 0;
float distancia_mostrada = NAN;
int transmisiones_ciclo = 0;
String ultimo_mensaje;
}  // namespace sil
SerialStub Serial;
TwoWire Wire, Wire1;

// El firmware se incluye tal cual, sin modificaciones.
#include "../../firmware/src/sensor_inferencia/main.cpp"

int main(int argc, char** argv) {
  if (argc < 3) {
    std::fprintf(stderr, "uso: %s registro.csv salida.csv\n", argv[0]);
    return 1;
  }
  std::ifstream in(argv[1]);
  std::string linea;
  std::getline(in, linea);  // encabezado: Timestamp,Temperatura_C,Humedad_%,Presion_hPa,Resistencia_Gas_Ohms
  while (std::getline(in, linea)) {
    std::stringstream ss(linea);
    std::string ts, t, h, p, g;
    std::getline(ss, ts, ',');
    std::getline(ss, t, ',');
    std::getline(ss, h, ',');
    std::getline(ss, p, ',');
    std::getline(ss, g, ',');
    sil::filas.push_back({std::strtof(t.c_str(), nullptr), std::strtof(h.c_str(), nullptr),
                          std::strtof(p.c_str(), nullptr), std::strtof(g.c_str(), nullptr)});
  }
  std::FILE* out = std::fopen(argv[2], "w");
  std::fprintf(out, "ciclo,millis,distancia,acumulador,transmision\n");
  setup();
  for (size_t k = 0; sil::siguiente < sil::filas.size(); k++) {
    sil::reloj_ms += INTERVALO_MUESTREO;
    sil::distancia_mostrada = NAN;
    sil::transmisiones_ciclo = 0;
    loop();
    std::fprintf(out, "%zu,%lu,%.6g,%.3f,%d\n", k, sil::reloj_ms, sil::distancia_mostrada,
                 leaky_bucket, sil::transmisiones_ciclo);
  }
  std::fclose(out);
  std::printf("ciclos procesados: %zu\n", sil::siguiente);
  return 0;
}
