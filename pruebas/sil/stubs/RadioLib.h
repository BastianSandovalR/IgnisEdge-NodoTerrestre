// Radio simulada: cuenta las transmisiones del ciclo actual.
#pragma once
#include "Arduino.h"

#define RADIOLIB_ERR_NONE 0

namespace sil {
extern int transmisiones_ciclo;
extern String ultimo_mensaje;
}

struct Module {
  Module(int, int, int, int) {}
};

class SX1262 {
 public:
  SX1262(Module*) {}
  int begin(float) { return RADIOLIB_ERR_NONE; }
  int transmit(String& m) {
    sil::transmisiones_ciclo++;
    sil::ultimo_mensaje = m;
    return RADIOLIB_ERR_NONE;
  }
};
