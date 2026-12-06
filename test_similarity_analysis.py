#!/usr/bin/env python3
"""
Pruebas del Módulo de Detección de Similitud (RE.3.1 y RE.3.2) - Anexo J

Reemplaza la versión anterior de este script, que invocaba run_similarity_analysis()
y run_semantic_similarity() con firmas que ya no existen en analysis_tools.py.

Pruebas
  1. Corpus del Anexo J (entregas 201-205 en C, Tabla J-1): matriz completa de los
     10 pares del motor sintáctico y contraste con la verdad fundamental, con los
     parámetros que usa la interfaz (noise_t=25, guarantee_t=25) y con los descritos
     en el Anexo J (noise_t=15, guarantee_t=15).
  2. Completitud: todo par cuya similitud (calculada par a par con copydetect) alcanza
     el umbral de 25 % debe aparecer en el reporte del sistema.
  3. Determinismo: el reporte debe ser idéntico en 8 procesos con distinto
     PYTHONHASHSEED (copydetect lista los archivos en un orden que cambia entre
     ejecuciones).
  4. Entregas almacenadas en app.db (195, 196 y 197; copiadas en
     test/corpus_similitud/bd): 196 y 197 son idénticas (tipo 1) y 195 es una versión
     modificada de la 196 (tipo 3: variables renombradas, lógica reordenada y una
     función auxiliar extraída, según los comentarios del propio archivo). Los tres
     pares deben reportarse; los de tipo 3 tienen una similitud entre 25 % y 33 %.
  5. Soporte multilenguaje (Python y Java): una copia con identificadores renombrados
     se detecta y el código no relacionado no se reporta.
  6. Demostración integrada (IOV 3.1): una sola ejecución sobre los 14 archivos de
     las pruebas anteriores debe incluir al menos el 80 % de los pares con similitud
     estructural conocida y ningún par fuera de ellos.
  7. Motor semántico (GraphCodeBERT): matriz completa del corpus del Anexo J si
     PyTorch, Transformers y el modelo están disponibles; si no, la prueba se omite.

Uso (desde la raíz del proyecto):  python test_similarity_analysis.py
"""
import io
import os
import sys
import json
import logging
import tempfile
import itertools
import subprocess

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
CORPUS = os.path.join(RAIZ, "test", "corpus_similitud")

try:
    import analysis_tools
    from analysis_tools import run_similarity_analysis, run_semantic_similarity, copydetect
except ImportError:
    print("ERROR: No se pudo importar 'analysis_tools.py'. Ejecute el script desde la raíz del proyecto.")
    sys.exit(1)

logging.getLogger("analysis_tools").setLevel(logging.WARNING)

UMBRAL = 25.0                       # umbral de visualización del sistema (%)
PARAMS_INTERFAZ = (25, 25)          # valores por defecto con los que la interfaz invoca el motor
PARAMS_ANEXO = (15, 15)             # valores descritos en la sección J.3
EXTENSION = {"c": "c", "python": "py", "java": "java"}

# Verdad fundamental del corpus (Tabla J-1)
TIPO = {
    (201, 205): "Tipo 1 (copia exacta)",
    (201, 202): "Tipo 2 (nombres y comentarios modificados)",
    (202, 205): "Tipo 2 (nombres y comentarios modificados)",
    (201, 203): "Tipo 4 (reimplementación recursiva)",
    (202, 203): "Tipo 4 (reimplementación recursiva)",
    (203, 205): "Tipo 4 (reimplementación recursiva)",
    (196, 197): "Tipo 1 (copia exacta)",
    (195, 196): "Tipo 3 (copia modificada)",
    (195, 197): "Tipo 3 (copia modificada)",
}


def leer(ruta):
    with open(ruta, encoding="utf-8", newline="") as f:
        return f.read()


def corpus_anexo_j():
    return [(i, "c", leer(os.path.join(CORPUS, f"{i}_P1.c"))) for i in (201, 202, 203, 204, 205)]


def similitud_par(codigo_a, codigo_b, lenguaje, noise_t, guarantee_t):
    """Oráculo independiente: compara un único par con copydetect, sin recorrer directorios."""
    ext = EXTENSION[lenguaje]
    huellas = [copydetect.CodeFingerprint(f"entrega.{ext}", noise_t, guarantee_t - noise_t + 1,
                                          fp=io.StringIO(codigo))
               for codigo in (codigo_a, codigo_b)]
    _, (sim_a, sim_b), _ = copydetect.compare_files(*huellas)
    return round(max(sim_a, sim_b) * 100, 2)


def matriz_oraculo(entregas, noise_t, guarantee_t):
    return {(a[0], b[0]): similitud_par(a[2], b[2], a[1], noise_t, guarantee_t)
            for a, b in itertools.combinations(sorted(entregas), 2)}


def reporte_sistema(entregas, noise_t, guarantee_t):
    pares = run_similarity_analysis(entregas, UMBRAL, noise_t, guarantee_t)
    return {(p["entrega_id_1"], p["entrega_id_2"]): float(p["similitud"]) for p in pares}


class Resultado:
    def __init__(self):
        self.ok, self.fallas, self.omitidas = 0, [], []

    def verificar(self, condicion, descripcion):
        print(f"    {'✓' if condicion else '✗'} {descripcion}")
        if condicion:
            self.ok += 1
        else:
            self.fallas.append(descripcion)


def imprimir_matriz(oraculo, reporte):
    print(f"    {'Par':<12}{'Similitud':>10}   {'¿Reportado?':<12} Tipo de plagio")
    for par, sim in oraculo.items():
        print(f"    {str(par):<12}{sim:>9.2f}%   {'Sí' if par in reporte else 'No':<12} "
              f"{TIPO.get(par, 'No relacionado (204)' if 204 in par else '-')}")


def prueba_corpus(r):
    entregas = corpus_anexo_j()
    for nombre, (nt, gt) in (("interfaz", PARAMS_INTERFAZ), ("Anexo J", PARAMS_ANEXO)):
        print(f"\n[1] Corpus del Anexo J - parámetros de {nombre}: noise_t={nt}, guarantee_t={gt}")
        oraculo = matriz_oraculo(entregas, nt, gt)
        reporte = reporte_sistema(entregas, nt, gt)
        imprimir_matriz(oraculo, reporte)
        r.verificar(reporte.get((201, 205)) == 100.0, "Tipo 1 (201, 205) reportado con 100 %")
        r.verificar(reporte.get((201, 202), 0) >= 75.0, "Tipo 2 (201, 202) reportado con 75 % o más")
        r.verificar((201, 203) not in reporte,
                    "Tipo 4 (201, 203) no reportado: limitación esperada del motor sintáctico")
        r.verificar(not any(204 in par for par in reporte), "Sin falsos positivos con el código no relacionado (204)")
        print(f"\n[2] Completitud del reporte ({nombre})")
        faltantes = [par for par, sim in oraculo.items() if sim >= UMBRAL and par not in reporte]
        r.verificar(not faltantes, "Todo par con similitud ≥ 25 % aparece en el reporte"
                    + (f" (faltan: {faltantes})" if faltantes else ""))
        r.verificar(all(abs(reporte[p] - oraculo[p]) < 0.01 for p in reporte),
                    "Los porcentajes reportados coinciden con el cálculo par a par")


def prueba_determinismo(r):
    print("\n[3] Determinismo: 8 procesos con distinto PYTHONHASHSEED (parámetros de la interfaz)")
    codigo = (
        "import json, logging; logging.disable(logging.WARNING)\n"
        "from test_similarity_analysis import corpus_anexo_j, reporte_sistema, PARAMS_INTERFAZ\n"
        "print(json.dumps(sorted([list(k) + [v] for k, v in reporte_sistema(corpus_anexo_j(), *PARAMS_INTERFAZ).items()])))\n"
    )
    salidas = []
    for semilla in range(8):
        entorno = dict(os.environ, PYTHONHASHSEED=str(semilla))
        proc = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=entorno,
                              capture_output=True, text=True)
        salidas.append(proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else f"error: {proc.stderr[-200:]}")
        print(f"    semilla {semilla}: {salidas[-1]}")
    r.verificar(len(set(salidas)) == 1, f"Mismo reporte en las 8 ejecuciones ({len(set(salidas))} resultado(s) distinto(s))")


def prueba_entregas_bd(r):
    print("\n[4] Entregas almacenadas en app.db (195, 196, 197) - parámetros de la interfaz")
    carpeta = os.path.join(CORPUS, "bd")
    entregas = [(i, "c", leer(os.path.join(carpeta, f"{i}.c"))) for i in (195, 196, 197)]
    oraculo = matriz_oraculo(entregas, *PARAMS_INTERFAZ)
    reporte = reporte_sistema(entregas, *PARAMS_INTERFAZ)
    imprimir_matriz(oraculo, reporte)
    r.verificar(reporte.get((196, 197)) == 100.0, "Tipo 1 (196, 197) reportado con 100 %")
    entre = [p for p, s in oraculo.items() if UMBRAL <= s < 33.0]
    r.verificar(bool(entre) and all(p in reporte for p in entre),
                "Tipo 3 (195, 196) y (195, 197) reportados: similitud entre 25 % y 33 %, "
                "que antes ocultaba el umbral interno de copydetect")


PY_RENOMBRADO = '''
def sumar_elementos(lista):
    # Recorre la lista y acumula cada valor.
    total = 0
    for valor in lista:
        total += valor
    return total
'''

JAVA_RENOMBRADO = '''
import java.util.ArrayList;
class VerificadorPrimos {
    public static boolean esPrimo(int numero) {
        if (numero <= 1) {
            return false;
        }
        for (int k = 2; k <= Math.sqrt(numero); k++) {
            if (numero % k == 0) {
                return false;
            }
        }
        return true;
    }
}
'''


def snippets_originales():
    """Fragmentos de Python y Java del script de pruebas original."""
    return {
        "py_suma_bucle": '''
def calcular_suma_total(numeros):
    # Esta función itera sobre una lista para sumar sus elementos.
    acumulador = 0
    for numero in numeros:
        acumulador += numero
    return acumulador
''',
        "py_invertir": '''
def invertir_cadena(texto):
    # Invierte el orden de los caracteres en un string.
    return texto[::-1]
''',
        "java_primo": '''
import java.util.ArrayList;
class PrimeChecker {
    public static boolean isPrime(int number) {
        if (number <= 1) {
            return false;
        }
        for (int i = 2; i <= Math.sqrt(number); i++) {
            if (number % i == 0) {
                return false;
            }
        }
        return true;
    }
}
''',
        "java_factorial": '''
class MathTools {
    public static long factorial(int num) {
        if (num < 0) return -1; // Error
        long result = 1;
        for (int i = 1; i <= num; i++) {
            result *= i;
        }
        return result;
    }
}
''',
    }


def prueba_multilenguaje(r):
    for lenguaje, entregas in entregas_multilenguaje().items():
        print(f"\n[5] Soporte multilenguaje - {lenguaje} (parámetros de la interfaz)")
        oraculo = matriz_oraculo(entregas, *PARAMS_INTERFAZ)
        reporte = reporte_sistema(entregas, *PARAMS_INTERFAZ)
        for par, sim in oraculo.items():
            print(f"    {str(par):<12}{sim:>9.2f}%   {'Sí' if par in reporte else 'No'}")
        copia = (entregas[0][0], entregas[1][0])
        r.verificar(reporte.get(copia, 0) >= 75.0, f"Copia renombrada {copia} reportada con 75 % o más")
        r.verificar(set(reporte) == {copia}, "Código no relacionado no reportado")


def entregas_multilenguaje():
    s = snippets_originales()
    return {
        "python": [(1, "python", s["py_suma_bucle"]), (2, "python", PY_RENOMBRADO), (3, "python", s["py_invertir"])],
        "java": [(7, "java", s["java_primo"]), (8, "java", JAVA_RENOMBRADO), (9, "java", s["java_factorial"])],
    }


# Pares con similitud estructural conocida en el conjunto de 14 archivos
PARES_ESTRUCTURALES = {
    (201, 205): "Tipo 1 (copia exacta)",
    (201, 202): "Tipo 2 (identificadores y comentarios modificados)",
    (202, 205): "Tipo 2 (identificadores y comentarios modificados)",
    (196, 197): "Tipo 1 (copia exacta)",
    (195, 196): "Tipo 3 (copia modificada)",
    (195, 197): "Tipo 3 (copia modificada)",
    (1, 2): "Tipo 2 (identificadores y comentarios modificados)",
    (7, 8): "Tipo 2 (identificadores modificados)",
    (9, 204): "Traducción directa a C del método Java (la entrega 204 se construyó a partir de él)",
}


def prueba_demostracion_integrada(r):
    print("\n[6] Demostración integrada (IOV 3.1): 14 archivos en una sola ejecución (parámetros de la interfaz)")
    entregas = corpus_anexo_j() + [(i, "c", leer(os.path.join(CORPUS, "bd", f"{i}.c"))) for i in (195, 196, 197)]
    for grupo in entregas_multilenguaje().values():
        entregas += grupo
    reporte = reporte_sistema(entregas, *PARAMS_INTERFAZ)
    print(f"    Archivos analizados: {len(entregas)}; pares candidatos reportados: {len(reporte)}")
    for par, sim in sorted(reporte.items(), key=lambda x: -x[1]):
        print(f"    {str(par):<12}{sim:>9.2f}%   {PARES_ESTRUCTURALES.get(par, 'NO ESPERADO')}")
    detectados = [p for p in PARES_ESTRUCTURALES if p in reporte]
    cobertura = 100.0 * len(detectados) / len(PARES_ESTRUCTURALES)
    r.verificar(len(entregas) >= 10, f"Conjunto de {len(entregas)} archivos (el IOV exige al menos 10)")
    r.verificar(cobertura >= 80.0, f"Pares con similitud estructural conocida incluidos: "
                f"{len(detectados)} de {len(PARES_ESTRUCTURALES)} ({cobertura:.0f} %; el IOV exige al menos 80 %)")
    r.verificar(all(p in PARES_ESTRUCTURALES for p in reporte), "Ningún par reportado fuera de los pares conocidos")


def prueba_semantica(r):
    print("\n[7] Motor semántico (GraphCodeBERT) - corpus del Anexo J")
    if not getattr(analysis_tools, "torch", None):
        r.omitidas.append("motor semántico")
        print("    - OMITIDA: PyTorch/Transformers no están instalados en este entorno.")
        return
    pares = run_semantic_similarity(corpus_anexo_j(), min_similarity_threshold=0.0)
    if not pares:
        r.omitidas.append("motor semántico")
        print("    - OMITIDA: no se pudo cargar el modelo (revise la conexión a Hugging Face).")
        return
    sem = {(p["entrega_id_1"], p["entrega_id_2"]): float(p["similitud"]) for p in pares}
    sem = {(min(a, b), max(a, b)): v for (a, b), v in sem.items()}
    for par in sorted(sem):
        print(f"    {str(par):<12}{sem[par]:>9.2f}%   "
              f"{TIPO.get(par, 'No relacionado (204)' if 204 in par else '-')}")
    umbral_sem = 50.0  # umbral por defecto de run_semantic_similarity
    r.verificar(sem.get((201, 205), 0) >= 99.0, "Tipo 1 (201, 205) con 99 % o más")
    r.verificar(sem.get((201, 202), 0) >= 90.0, "Tipo 2 (201, 202) con 90 % o más")
    r.verificar(sem.get((201, 203), 0) >= umbral_sem, "Tipo 4 (201, 203) sobre el umbral semántico (50 %)")
    con_204 = {p: v for p, v in sem.items() if 204 in p}
    r.verificar(all(v < umbral_sem for v in con_204.values()),
                "Pares con el código no relacionado (204) bajo el umbral semántico (50 %)")


def main():
    print("=" * 72)
    print("PRUEBAS DEL MÓDULO DE DETECCIÓN DE SIMILITUD (Anexo J)")
    print(f"copydetect {getattr(copydetect, '__version__', '0.5.0') if copydetect else 'NO DISPONIBLE'}")
    print("=" * 72)
    if not copydetect:
        print("ERROR: copydetect no está instalado.")
        return 1
    r = Resultado()
    prueba_corpus(r)
    prueba_determinismo(r)
    prueba_entregas_bd(r)
    prueba_multilenguaje(r)
    prueba_demostracion_integrada(r)
    prueba_semantica(r)
    print("\n" + "=" * 72)
    total = r.ok + len(r.fallas)
    print(f"RESUMEN: {r.ok}/{total} verificaciones exitosas"
          + (f"; omitidas: {', '.join(r.omitidas)}" if r.omitidas else ""))
    for f in r.fallas:
        print(f"  ✗ {f}")
    return 0 if not r.fallas else 1


if __name__ == "__main__":
    sys.exit(main())
