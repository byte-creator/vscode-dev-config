#include "arithmetic.h"
#include <iostream>

int main() {
    if (add(2, 3) != 5 || add(-2, 2) != 0) {
        std::cerr << "add() returned an unexpected value\n";
        return 1;
    }
    return 0;
}
