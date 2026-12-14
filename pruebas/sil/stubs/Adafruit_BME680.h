// Sensor simulado: cada medición a 320 °C entrega la siguiente fila del registro real.
// La medición "en sombra" a 200 °C no consume filas (su resultado se descarta en el firmware).
#pragma once
#include <cstddef>
#include <vector>

namespace sil {
struct Fila { float t, h, p, g; };
extern std::vector<Fila> filas;
extern size_t siguiente;
}

class Adafruit_BME680 {
 public:
  float temperature = 0, humidity = 0, pressure = 0, gas_resistance = 0;
  bool begin(int) { return true; }
  void setGasHeater(int temp, int) { calefactor = temp; }
  bool performReading() {
    if (calefactor != 320) return true;
    if (sil::siguiente >= sil::filas.size()) return false;
    const sil::Fila& f = sil::filas[sil::siguiente++];
    temperature = f.t; humidity = f.h; pressure = f.p * 100.0f; gas_resistance = f.g;
    return true;
  }
 private:
  int calefactor = 0;
};
