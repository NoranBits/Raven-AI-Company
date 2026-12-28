#include <iostream>
#include <cstdint>
int main() { const std::int32_t meter = 7; if (meter > static_cast<std::int32_t>(3)) { std::cout << static_cast<std::int32_t>(41) << std::endl; } else { std::cout << static_cast<std::int32_t>(17) << std::endl; } return 0; }
