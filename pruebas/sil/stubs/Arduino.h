// Sustitutos mínimos de la API de Arduino para compilar el firmware del nodo sensor en un
// computador (prueba software-in-the-loop). No modifican el algoritmo: solo reemplazan el
// hardware (reloj, sensor, radio y pantalla) por versiones simuladas.
#pragma once
#include <cmath>
#include <math.h>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

#define OUTPUT 1
#define LOW 0
#define HIGH 1
#define WHITE 1
#define ICACHE_RAM_ATTR

namespace sil {
extern unsigned long reloj_ms;   // reloj simulado
}
inline unsigned long millis() { return sil::reloj_ms; }
inline void delay(unsigned long ms) { sil::reloj_ms += ms; }
inline void pinMode(int, int) {}
inline void digitalWrite(int, int) {}

class String {
 public:
  std::string s;
  String() {}
  String(const char* c) : s(c) {}
  String(const std::string& x) : s(x) {}
  String(double v, int dec) {
    char b[64];
    std::snprintf(b, sizeof b, "%.*f", dec, v);
    s = b;
  }
  const char* c_str() const { return s.c_str(); }
  int length() const { return (int)s.size(); }
};
inline String operator+(const String& a, const String& b) { return String(a.s + b.s); }
inline String operator+(const String& a, const char* b) { return String(a.s + b); }
inline String operator+(const char* a, const String& b) { return String(std::string(a) + b.s); }

struct SerialStub {
  void begin(long) {}
  template <class T> void print(const T&) {}
  template <class T> void println(const T&) {}
};
extern SerialStub Serial;
