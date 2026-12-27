#include <iostream>
#include <cstdint>
int main() {
    std::int32_t counter = static_cast<std::int32_t>(0);
    while (counter < static_cast<std::int32_t>(32)) {
        if (counter > static_cast<std::int32_t>(0)) {
            std::cout << static_cast<std::int32_t>(7) << std::endl;
        } else {
            std::cout << static_cast<std::int32_t>(-3) << std::endl;
        }
        counter += static_cast<std::int32_t>(1);
    }
    return 0;
}
