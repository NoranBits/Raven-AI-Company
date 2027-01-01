#include <iostream>
#include <cstdint>
int main() { std::cout << (static_cast<std::int32_t>(-2147483648) + static_cast<std::int32_t>(1)) << std::endl; return 0; }
