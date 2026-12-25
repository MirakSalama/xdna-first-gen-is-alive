// SPDX-License-Identifier: MIT
#include <aie_api/aie.hpp>
#include <stdint.h>
// One signed 8x8 by 8x8 product, as two native 4-row blocks.
extern "C" void product(int8_t *ab, int32_t *out) {
    using Op = aie::mmul<4,8,8,int8_t,int8_t,acc32>;
    auto b = aie::load_v<64>(ab+64);
    for(int i=0;i<2;i++){
        Op m;
        m.mul(aie::load_v<32>(ab+32*i), b);
        aie::store_v(out+32*i, m.to_vector<int32_t>());
    }
}
