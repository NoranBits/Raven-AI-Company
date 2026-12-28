#include <cstdint>
#include <iostream>
#include <limits>

int main() {
    std::int32_t meter = -29;
    const std::int32_t read_result = meter;

    if ((read_result > 0 && read_result > std::numeric_limits<std::int32_t>::max() - 12) ||
        (read_result < 0 && read_result < std::numeric_limits<std::int32_t>::min() - 12)) {
        return 1;
    }

    const std::int32_t result = read_result + 12;
    std::cout << result << '\n' << std::flush;
    return 0;
}