#include <string.h>
void swapChars(char* a, char* b) {
    char temp = *a; *a = *b; *b = temp;
}
void reverseStringRecursive(char* str, int start, int end) {
    if (start >= end) return;
    swapChars(str + start, str + end);
    reverseStringRecursive(str, start + 1, end - 1);
}
