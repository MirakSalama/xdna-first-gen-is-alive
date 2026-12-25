// SPDX-License-Identifier: MIT
#include <aie_api/aie.hpp>
#include <stdint.h>
extern "C" void stream(int8_t* a,int8_t* w,int32_t* out) {
    constexpr int K = WIDTH==4 ? 16 : 8;
#if WIDTH==4
    using B=int4;
#else
    using B=int8_t;
#endif
    using MM=aie::mmul<4,K,8,int8_t,B,acc32>;
    int reps=(uint8_t)a[8192];
    MM m;
    for(int j=0;j<reps;j++){
        for(int i=0;i<2048/K;i++) {
            auto x=aie::load_v<4*K>(a+i*4*K);
            auto y=aie::load_v<64>(w+i*64).cast_to<B>();
            if(i==0 && j==0)m.mul(x,y);
            else m.mac(x,y);
        }
    }
    aie::store_v(out,m.to_vector<int32_t>());
}
