long factorial(int num) {
    if (num < 0) return -1; // Error
    long result = 1;
    for (int i = 1; i <= num; i++) {
        result *= i;
    }
    return result;
}
