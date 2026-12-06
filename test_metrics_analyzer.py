#!/usr/bin/env python3
"""
Pruebas del Módulo de Análisis de Métricas y Estilo (RE.2.1)

Verifica, con fragmentos de código de valores conocidos, el cálculo de métricas
para Python (módulo ast) y C (análisis basado en expresiones regulares):
conteo de clases, funciones y métodos, estructuras de control, comentarios,
porcentaje de docstrings y complejidad ciclomática por función.
Para Python, la complejidad se contrasta además con la librería radon.
"""
import sys
import logging

try:
    from analysis_tools import calculate_python_metrics, estimate_c_metrics
except ImportError:
    print("ERROR: No se pudo importar 'analysis_tools.py'. Ejecute el script desde la raíz del proyecto.")
    sys.exit(1)

try:
    from radon.complexity import cc_visit
except ImportError:
    cc_visit = None

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
log = logging.getLogger("test_metrics")

PY_CLASES = '''import os
from math import sqrt


class Punto:
    """Punto en el plano."""

    def __init__(self, x, y):
        self.x = x
        self.y = y

    def distancia(self, otro):
        """Distancia euclidiana."""
        return sqrt((self.x - otro.x) ** 2 + (self.y - otro.y) ** 2)


def clasificar(n):
    # Clasifica un número
    if n < 0:
        return "negativo"
    elif n == 0:
        return "cero"
    for i in range(3):
        if i == n and n > 1:
            return "pequeño"
    return "positivo"


def externa(lista):
    """Usa una función anidada."""
    def interna(v):
        return v if v > 0 else 0
    total = 0
    while lista:
        total += interna(lista.pop())
    return total
'''

PY_EXCEPCIONES = '''def procesar(datos):
    """Procesa una lista de cadenas."""
    try:
        valores = [int(x) for x in datos if x]
    except ValueError:
        return []
    except TypeError:
        return None
    return [v for v in valores if v > 0 or v == -1]
'''

PY_SINTAXIS = "def roto(:\n    return 1\n"

C_KR = '''#include <stdio.h>

/* Calcula el máximo */
int maximo(int a, int b) {
  if (a > b) {
    return a;
  }
  return b;
}

// Suma de 1 a n
int sumar(int n) {
  int s = 0;
  for (int i = 1; i <= n; i++) {
    s += i;
  }
  return s;
}

int main() {
  int x = maximo(3, 4);
  while (x > 0) {
    x--;
  }
  printf("%d\\n", sumar(10));
  return 0;
}
'''

C_ALLMAN = '''#include <stdio.h>

int evaluar(int a, int b)
{
  if (a > 0 && b > 0)
  {
    return 1;
  }
  switch (a)
  {
    case 1:
      return 2;
    case 2:
      return 3;
    default:
      return 0;
  }
}

int main()
{
  return evaluar(1, 2);
}
'''

CASOS = [
    {"nombre": "py_clases_y_funciones_anidadas", "lenguaje": "python", "codigo": PY_CLASES,
     "esperado": {"total_classes": 1, "total_functions": 3, "total_methods": 2, "comment_count": 1,
                  "if_count": 3, "for_count": 1, "while_count": 1, "docstring_percentage": 40.0},
     "complejidad": {"clasificar": 6, "externa": 2, "interna": 2, "Punto.__init__": 1, "Punto.distancia": 1}},
    {"nombre": "py_excepciones_y_comprensiones", "lenguaje": "python", "codigo": PY_EXCEPCIONES,
     "esperado": {"total_functions": 1, "total_methods": 0, "docstring_percentage": 100.0},
     "complejidad": {"procesar": 8}},
    {"nombre": "py_error_de_sintaxis", "lenguaje": "python", "codigo": PY_SINTAXIS, "espera_error": True},
    {"nombre": "c_tres_funciones_estilo_kr", "lenguaje": "c", "codigo": C_KR,
     "esperado": {"function_count": 3, "comment_lines": 2, "if_count": 1, "for_count": 1, "while_count": 1},
     "complejidad": {"maximo": 2, "sumar": 2, "main": 2}},
    {"nombre": "c_estilo_allman_switch_y_operadores_logicos", "lenguaje": "c", "codigo": C_ALLMAN,
     "esperado": {"function_count": 2},
     "complejidad": {"evaluar": 5, "main": 1}},
]


def complejidad_radon(codigo):
    """Complejidad por función según radon (incluye métodos y funciones anidadas)."""
    res = {}
    if not cc_visit:
        return res
    def registrar(bloque, prefijo=""):
        nombre = f"{prefijo}{bloque.name}"
        if hasattr(bloque, "methods"):
            for m in bloque.methods:
                registrar(m, f"{bloque.name}.")
            return
        res[nombre] = bloque.complexity
        for c in getattr(bloque, "closures", []):
            registrar(c)
    for b in cc_visit(codigo):
        registrar(b)
    return res


def ejecutar_caso(caso):
    log.info("Caso: %s (%s)", caso["nombre"], caso["lenguaje"])
    metr = calculate_python_metrics(caso["codigo"]) if caso["lenguaje"] == "python" else estimate_c_metrics(caso["codigo"])
    errores = []
    if caso.get("espera_error"):
        if "error" not in metr:
            errores.append("se esperaba un mensaje de error de sintaxis")
    else:
        for clave, valor in caso["esperado"].items():
            if metr.get(clave) != valor:
                errores.append(f"{clave}: obtenido {metr.get(clave)}, esperado {valor}")
        detalles = metr.get("function_details", {})
        for funcion, cc in caso["complejidad"].items():
            obtenido = detalles.get(funcion, {}).get("complexity")
            if obtenido != cc:
                errores.append(f"complejidad de {funcion}: obtenido {obtenido}, esperado {cc}")
        if caso["lenguaje"] == "python" and cc_visit:
            for funcion, cc in complejidad_radon(caso["codigo"]).items():
                if funcion in caso["complejidad"] and cc != caso["complejidad"][funcion]:
                    errores.append(f"radon calcula {cc} para {funcion}")
    if errores:
        for e in errores:
            log.error("  ✗ %s", e)
        return False
    log.info("  ✓ Prueba exitosa")
    return True


def main():
    resultados = [ejecutar_caso(c) for c in CASOS]
    py = [r for r, c in zip(resultados, CASOS) if c["lenguaje"] == "python"]
    cc = [r for r, c in zip(resultados, CASOS) if c["lenguaje"] == "c"]
    log.info("=" * 60)
    log.info("RESUMEN: Python %d/%d, C %d/%d, total %d/%d pruebas exitosas",
             sum(py), len(py), sum(cc), len(cc), sum(resultados), len(resultados))
    return 0 if all(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
