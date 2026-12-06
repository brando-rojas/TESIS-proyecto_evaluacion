#include <math.h>  // Para sqrt, M_PI, fabs, pow
#include <stdio.h>

// Definición de la constante para la comparación de flotantes
#define TOLERANCIA 0.01

#define M_PI 3.14159265358979323846264338327950288

// En C, tradicionalmente se usa 0 para falso y cualquier otro valor (usualmente
// 1) para verdadero.
#define VERDADERO 1
#define FALSO 0

int main() {
  // Declaración de variables
  double pendiente1, ordenada1;
  double pendiente2, ordenada2;
  double radio;
  double centroX, centroY;
  double puntoX, puntoY;
  double distancia;
  int calcularAB = FALSO;  // Usamos int: 0 para FALSO, 1 para VERDADERO
  int esInscrito = FALSO;
  int esCentral = FALSO;
  double gradosAngulo;
  double arcoAB;

  // Ingreso de datos de la recta 1
  printf("Ingrese la pendiente y ordenada de la recta 1:\n");
  if (scanf("%lf %lf", &pendiente1, &ordenada1) != 2) {
    printf("Error al leer datos de la recta 1.\n");
    return 1;
  }

  // Ingreso de datos de la recta 2
  printf("Ingrese la pendiente y ordenada de la recta 2:\n");
  if (scanf("%lf %lf", &pendiente2, &ordenada2) != 2) {
    printf("Error al leer datos de la recta 2.\n");
    return 1;
  }

  // Verificar si las rectas son paralelas
  if (fabs(pendiente1 - pendiente2) < TOLERANCIA) {
    printf("Las rectas ingresadas son paralelas\n");
  } else {
    // Ingreso del radio
    printf("Ingrese el radio: \n");
    if (scanf("%lf", &radio) != 1) {
      printf("Error al leer el radio.\n");
      return 1;
    }

    // Verificar si el radio es válido
    if (radio > 0) {
      // Ingreso de las coordenadas del centro
      printf(
          "Ingrese las coordenadas x e y del centro de la circunferencia: \n");
      if (scanf("%lf %lf", &centroX, &centroY) != 2) {
        printf("Error al leer coordenadas del centro.\n");
        return 1;
      }

      // Calcular el punto de intersección
      puntoX = (ordenada2 - ordenada1) / (pendiente1 - pendiente2);
      puntoY = pendiente1 * puntoX + ordenada1;

      // Calcular la distancia del punto de intersección al centro
      distancia = sqrt(pow(puntoX - centroX, 2) + pow(puntoY - centroY, 2));

      printf("El punto de Interseccion de las rectas es: x: %lf, y: %lf\n",
             puntoX, puntoY);

      calcularAB = VERDADERO;
      esInscrito = FALSO;
      esCentral = FALSO;

      // Clasificar el ángulo
      if (fabs(radio - distancia) < TOLERANCIA) {
        printf("El angulo es Inscrito\n");
        esInscrito = VERDADERO;
      } else {
        if (distancia > radio) {
          printf("El angulo es Exterior\n");
          calcularAB = FALSO;
        } else {
          if (fabs(puntoX - centroX) < TOLERANCIA &&
              fabs(puntoY - centroY) < TOLERANCIA) {
            printf("El angulo es Central\n");
            esCentral = VERDADERO;
          } else {
            printf(
                "El angulo no corresponde a un angulo central, inscrito o "
                "exterior\n");
            calcularAB = FALSO;
          }
        }
      }

      // Calcular longitud de arco si aplica
      if (calcularAB == VERDADERO) {  // Comparamos con VERDADERO
        printf("Ingrese el valor del angulo en grados sexagesimales: \n");
        if (scanf("%lf", &gradosAngulo) != 1) {
          printf("Error al leer los grados del ángulo.\n");
          return 1;
        }

        if (gradosAngulo > 0) {
          if (esCentral == VERDADERO) {
            arcoAB = M_PI * radio * (gradosAngulo / 180.0);
          } else if (esInscrito == VERDADERO) {
            arcoAB = (M_PI * gradosAngulo) /
                     90.0;  // SEGÚN FÓRMULA (3) DEL ENUNCIADO
          }
          // No necesitamos un 'else' aquí si calcularAB ya se aseguró de que
          // sea central o inscrito
          printf("La medida del arco AB es: %lf\n", arcoAB);
        } else {
          printf("El angulo debe ser mayor a cero\n");
        }
      }

    } else {
      printf("El radio ingresado no es correcto\n");
    }
  }

  return 0;
}