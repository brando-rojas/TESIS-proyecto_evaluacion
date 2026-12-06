#!/usr/bin/env python3
"""
Prueba de integración de la configuración de análisis por examen (RE.4.1)

Trabaja sobre una copia temporal de app.db (la base de datos del proyecto no se
modifica) y reevalúa entregas reales almacenadas del examen "Examen Test 2024-1"
(pregunta 8, lenguaje C, 7 casos de prueba de 1 punto):

  1. Para cada combinación de formato y métricas habilitados en el examen, ejecuta
     evaluator.evaluar_entrega() sobre la entrega 196 y verifica qué análisis se
     ejecutan, qué se registra en la base de datos y qué muestra la retroalimentación.
  2. Regresión de puntajes: la reevaluación de las entregas 195, 196 y 197 reproduce
     los puntajes de casos de prueba almacenados.
  3. Rúbrica con LLM: la llamada a la API se sustituye por un doble de prueba que
     devuelve una respuesta con el formato JSON pedido en el prompt (sin red ni clave
     de API). Se verifica que los criterios se guarden y que un puntaje mayor al
     máximo del criterio se ajuste a ese máximo.
  4. Indicador habilitar_similitud: con el indicador desactivado, la ruta de análisis
     de similitud no se ejecuta; con el indicador activado, sí.

Requisitos: gcc y clang-format en el PATH, y las dependencias de requirements.txt.
Uso (desde la raíz del proyecto):  python test_configuracion_examen.py
"""
import os
import sys
import json
import shutil
import logging
import tempfile
import warnings

RAIZ = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="prueba_config_")
shutil.copy(os.path.join(RAIZ, "app.db"), os.path.join(TMP, "app.db"))
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(TMP, "app.db")
sys.path.insert(0, RAIZ)
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

from app import app                       # noqa: E402
from extensions import db                 # noqa: E402
from models import (Entrega, Evaluacion, AnalisisResultado, ResultadoDeEvaluacion,   # noqa: E402
                    ResultadoCriterioLLM, AnalisisSimilitud, Usuario)
import evaluator                          # noqa: E402

ENTREGA = 196
PUNTAJES_ALMACENADOS = {195: 0.0, 196: 7.0, 197: 7.0}


class Resultado:
    def __init__(self):
        self.ok, self.fallas = 0, []

    def verificar(self, condicion, descripcion):
        print(f"    {'✓' if condicion else '✗'} {descripcion}")
        if condicion:
            self.ok += 1
        else:
            self.fallas.append(descripcion)


def llm_simulado(messages):
    """Doble de prueba: devuelve una evaluación con el formato pedido en el prompt."""
    contenido = messages[0]["content"]
    rubrica = json.loads(contenido.split("RÚBRICA DE EVALUACIÓN (JSON):", 1)[1].rsplit("---", 1)[0])
    criterios = []
    for i, c in enumerate(rubrica["criterios"]):
        maximo = c["max_puntaje_criterio"]
        criterios.append({
            "criterio_nombre": c["nombre"],
            "puntaje_obtenido": maximo + 1 if i == 0 else maximo / 2,   # el primero excede el máximo
            "max_puntaje_criterio": maximo,
            "feedback_criterio": "Respuesta simulada para la prueba de integración.",
        })
    llm_simulado.llamadas += 1
    return {"feedback_general": "Retroalimentación general simulada.", "resultados_criterios": criterios}


llm_simulado.llamadas = 0


def prueba_combinaciones(r):
    print(f"\n[1] Combinaciones de análisis habilitados (entrega {ENTREGA})")
    entrega = Entrega.query.get(ENTREGA)
    config = entrega.pregunta.examen.configuracion_examen
    for formato, metricas in ((True, True), (False, False), (True, False), (False, True)):
        config.habilitar_formato, config.habilitar_metricas = formato, metricas
        db.session.commit()
        estado = evaluator.evaluar_entrega(entrega)
        ev = Evaluacion.query.filter_by(entrega_id=ENTREGA).first()
        registros = AnalisisResultado.query.filter_by(entrega_id=ENTREGA).count()
        casos = ResultadoDeEvaluacion.query.filter_by(evaluacion_id=ev.id).count()
        fb = ev.feedback
        print(f"  formato={'sí' if formato else 'no'}, métricas={'sí' if metricas else 'no'} -> "
              f"estado={estado}, puntaje={ev.puntaje_obtenido}, casos={casos}, registros de formato={registros}")
        r.verificar(estado == "completada" and casos == 7, "Evaluación completada con los 7 casos de prueba")
        r.verificar(registros == (1 if formato else 0),
                    "Registro del análisis de formato " + ("presente" if formato else "ausente"))
        r.verificar(("REPORTE DE MÉTRICAS" in fb) == metricas,
                    "Reporte de métricas " + ("incluido" if metricas else "omitido") + " en la retroalimentación")
        deshabilitados = fb.count("(Deshabilitado para este examen)")
        r.verificar(deshabilitados == (not formato) + (not metricas),
                    f"Mensajes de análisis deshabilitado: {deshabilitados}")


def prueba_regresion_puntajes(r):
    print("\n[2] Regresión de puntajes de casos de prueba")
    for entrega_id, esperado in PUNTAJES_ALMACENADOS.items():
        evaluator.evaluar_entrega(Entrega.query.get(entrega_id))
        obtenido = Evaluacion.query.filter_by(entrega_id=entrega_id).first().puntaje_obtenido
        r.verificar(obtenido == esperado, f"Entrega {entrega_id}: {obtenido} (almacenado: {esperado})")


def prueba_llm(r):
    print("\n[3] Rúbrica con LLM (doble de prueba, sin llamada a la API)")
    original = evaluator.llamar_api_openai_llm
    evaluator.llamar_api_openai_llm = llm_simulado
    try:
        entrega = Entrega.query.get(ENTREGA)
        rubrica = json.loads(entrega.pregunta.rubrica_evaluacion)["criterios"]
        evaluator.evaluar_entrega(entrega)
        ev = Evaluacion.query.filter_by(entrega_id=ENTREGA).first()
        criterios = ResultadoCriterioLLM.query.filter_by(evaluacion_id=ev.id).order_by(ResultadoCriterioLLM.id).all()
        r.verificar(llm_simulado.llamadas == 1, "Se construyó el prompt y se invocó una vez al LLM")
        r.verificar(len(criterios) == len(rubrica), f"Se guardaron {len(criterios)} de {len(rubrica)} criterios de la rúbrica")
        r.verificar(bool(criterios) and criterios[0].puntaje_obtenido_llm == rubrica[0]["max_puntaje_criterio"],
                    "Un puntaje mayor al máximo del criterio se ajusta al máximo")
        r.verificar(ev.feedback_llm_general == "Retroalimentación general simulada.", "Se guardó el feedback general")
    finally:
        evaluator.llamar_api_openai_llm = original


def prueba_indicador_similitud(r):
    print("\n[4] Indicador habilitar_similitud en la ruta de análisis de similitud")
    import routes
    original = routes.run_similarity_analysis
    llamadas = []

    def espia(*args, **kwargs):          # registra cada invocación del motor sintáctico
        llamadas.append(1)
        return original(*args, **kwargs)

    routes.run_similarity_analysis = espia
    app.config["WTF_CSRF_ENABLED"] = False
    entrega = Entrega.query.get(ENTREGA)
    examen = entrega.pregunta.examen
    docente = next(u for u in Usuario.query.filter_by(rol="docente").all() if examen.horario in u.horarios)
    try:
        for habilitado in (False, True):
            examen.configuracion_examen.habilitar_similitud = habilitado
            AnalisisSimilitud.query.delete()
            db.session.commit()
            llamadas.clear()
            with app.test_client() as cliente:
                with cliente.session_transaction() as sesion:
                    sesion["_user_id"] = str(docente.id)
                    sesion["_fresh"] = True
                resp = cliente.post(f"/docente/examen/{examen.id}/analizar_similitud?tipo_analisis=sintactico")
            pares = AnalisisSimilitud.query.count()
            print(f"  habilitar_similitud={habilitado}: HTTP {resp.status_code}, "
                  f"invocaciones del motor={len(llamadas)}, pares registrados={pares}")
            if habilitado:
                r.verificar(len(llamadas) == 1 and pares == 3,
                            "Con el indicador activado, el análisis se ejecuta y registra los 3 pares de las entregas 195-197")
            else:
                r.verificar(not llamadas and pares == 0, "Con el indicador desactivado, el análisis no se ejecuta")
    finally:
        routes.run_similarity_analysis = original


def main():
    print("=" * 72)
    print("PRUEBA DE INTEGRACIÓN: CONFIGURACIÓN DE ANÁLISIS POR EXAMEN (RE.4.1)")
    print("=" * 72)
    r = Resultado()
    evaluator.llamar_api_openai_llm = lambda messages: None   # sin red en las pruebas 1, 2 y 4
    try:
        with app.app_context():
            prueba_combinaciones(r)
            prueba_regresion_puntajes(r)
            prueba_llm(r)
            prueba_indicador_similitud(r)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    total = r.ok + len(r.fallas)
    print("\n" + "=" * 72)
    print(f"RESUMEN: {r.ok}/{total} verificaciones exitosas")
    for f in r.fallas:
        print(f"  ✗ {f}")
    return 0 if not r.fallas else 1


if __name__ == "__main__":
    sys.exit(main())
