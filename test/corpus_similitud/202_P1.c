#include <string.h>
// Da vuelta el texto recibido intercambiando sus extremos.
void invertirTexto(char* texto) {
    int izq = 0;
    int der = strlen(texto) - 1;
    char aux; // variable auxiliar para el intercambio
    while (izq < der) {
        aux = texto[izq];
        texto[izq] = texto[der];
        texto[der] = aux;
        izq++;
        der--;
    }
}
