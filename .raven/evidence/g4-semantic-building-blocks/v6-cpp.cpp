#include <iostream>
#include <cstdint>
int main() { std::int32_t counter = static_cast<std::int32_t>(0); while (counter < static_cast<std::int32_t>(4)) { std::cout << counter << std::endl; counter += static_cast<std::int32_t>(2); } return 0; }
