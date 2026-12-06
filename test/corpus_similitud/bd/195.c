#include <stdio.h>
#include <math.h>
#include <stdbool.h> // Se usa bool en lugar de int para las banderas

// Constante para el umbral de comparación de números flotantes
#define EPSILON 1e-2

// Definición de PI para consistencia
#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

// --- Prototipos de funciones helper ---
double compute_distance(double x1, double y1, double x2, double y2);

int main() {
    // ---- Declaración de Variables con nombres diferentes ----
    double m1, b1; // Recta 1
    double m2, b2; // Recta 2
    double circle_radius;
    double center_x, center_y;
    double intersection_x, intersection_y;
    
    // --- Banderas booleanas en lugar de int ---
    bool is_inscribed = false;
    bool is_central_angle = false;

    // --- Ingreso de datos de la primera recta ---
    printf("Enter parameters for line 1 (slope intercept): ");
    if (scanf("%lf %lf", &m1, &b1) != 2) {
        fprintf(stderr, "Input error for line 1.\n");
        return 1;
    }

    // --- Ingreso de datos de la segunda recta ---
    printf("Enter parameters for line 2 (slope intercept): ");
    if (scanf("%lf %lf", &m2, &b2) != 2) {
        fprintf(stderr, "Input error for line 2.\n");
        return 1;
    }

    // --- Comprobación de paralelismo (Guard Clause) ---
    // Si son paralelas, el programa termina aquí.
    if (fabs(m1 - m2) < EPSILON) {
        puts("Lines are parallel, no unique intersection.");
        return 0;
    }

    // --- Continuación si no son paralelas ---
    printf("Enter the circle's radius: ");
    if (scanf("%lf", &circle_radius) != 1) {
        fprintf(stderr, "Input error for radius.\n");
        return 1;
    }

    // --- Comprobación de validez del radio (Guard Clause) ---
    if (circle_radius <= 0) {
        puts("Invalid radius. Must be positive.");
        return 1;
    }

    printf("Enter the circle's center coordinates (x y): ");
    if (scanf("%lf %lf", &center_x, &center_y) != 2) {
        fprintf(stderr, "Input error for center coordinates.\n");
        return 1;
    }

    // --- Cálculo del punto de intersección ---
    intersection_x = (b2 - b1) / (m1 - m2);
    intersection_y = m1 * intersection_x + b1;
    printf("Line intersection point is at (%.2f, %.2f)\n", intersection_x, intersection_y);

    // --- Cálculo de la distancia usando una función helper ---
    double dist_to_center = compute_distance(intersection_x, intersection_y, center_x, center_y);

    // --- Clasificación del ángulo (lógica reordenada) ---
    bool calculate_arc = false;
    if (fabs(dist_to_center - circle_radius) < EPSILON) {
        puts("Angle type: Inscribed");
        is_inscribed = true;
        calculate_arc = true;
    } else if (dist_to_center < circle_radius) {
        if (fabs(dist_to_center) < EPSILON) { // El punto de intersección es el centro
            puts("Angle type: Central");
            is_central_angle = true;
            calculate_arc = true;
        } else {
            puts("Angle is internal but neither central nor inscribed.");
        }
    } else { // distancia > radio
        puts("Angle type: Exterior");
    }

    // --- Cálculo de la longitud del arco ---
    if (calculate_arc) {
        double angle_deg;
        printf("Enter the angle value in degrees: ");
        if (scanf("%lf", &angle_deg) != 1 || angle_deg <= 0) {
            fprintf(stderr, "Invalid angle value.\n");
            return 1;
        }

        double arc_length;
        if (is_central_angle) {
            arc_length = M_PI * circle_radius * (angle_deg / 180.0);
        } else { // Si no es central, debe ser inscrito (ya que calculate_arc es true)
            arc_length = (M_PI * angle_deg * circle_radius) / 90.0; // Fórmula (3) modificada
        }
        printf("The length of the arc AB is: %.4f\n", arc_length);
    }

    return 0;
}

// --- Función Helper para calcular la distancia ---
// Extraer esta lógica a una función es un cambio estructural común.
double compute_distance(double x1, double y1, double x2, double y2) {
    double dx = x1 - x2;
    double dy = y1 - y2;
    return sqrt(dx * dx + dy * dy);
}