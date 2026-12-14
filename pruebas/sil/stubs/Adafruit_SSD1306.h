// Pantalla simulada: guarda el valor numérico impreso a continuación de la etiqueta "Dist: ",
// que corresponde a la distancia de Mahalanobis calculada por el firmware en el ciclo.
#pragma once
#include <cstring>
#include "Arduino.h"
#include "Wire.h"

#define SSD1306_SWITCHCAPVCC 0x02

namespace sil {
extern float distancia_mostrada;
}

class Adafruit_SSD1306 {
 public:
  Adafruit_SSD1306(int, int, TwoWire*, int) {}
  bool begin(int, int) { return true; }
  void clearDisplay() {}
  void setTextColor(int) {}
  void setTextSize(int) {}
  void setCursor(int, int) {}
  void drawLine(int, int, int, int, int) {}
  void display() {}
  void invertDisplay(bool) {}
  void print(const char* s) { etiqueta = s; }
  void print(const String& s) { etiqueta = s.s; }
  void print(float, int) { etiqueta.clear(); }
  void println(const char*) { etiqueta.clear(); }
  void println(const String&) { etiqueta.clear(); }
  void println(float v, int) {
    if (etiqueta == "Dist: ") sil::distancia_mostrada = v;
    etiqueta.clear();
  }
 private:
  std::string etiqueta;
};
