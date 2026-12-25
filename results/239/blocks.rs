// SPDX-License-Identifier: MIT
// Fixed 233 geometry. Input floats must already be BF16-rounded, finite values.
#[inline(always)]
fn hi(x:f32)->u16{(x.to_bits()>>16) as u16}
#[no_mangle]
pub unsafe extern "C" fn encode(q:*const f32,k:*const f32,v:*const f32,o:*mut u16,kv:*mut u16){
    for b in 0..1024 {
        for t in 0..16 {
            let row=(t%4*4+t/4)*8;
            for h in 0..16 {
                for i in 0..8 {
                    for j in 0..8 {
                        *o.add(b*16384+t*1024+h*64+i*8+j)=hi(*q.add(b*16384+(row+i)*128+h*8+j));
                    }
                }
            }
        }
        for t in 0..8 {
            for h in 0..16 {
                for i in 0..8 {
                    for j in 0..8 {
                        let pos=b*8192+(t*8+i)*128+h*8+j;
                        *kv.add(b*16384+h*512+t*64+j*8+i)=hi(*k.add(pos));
                        *kv.add(b*16384+8192+t*1024+h*64+i*8+j)=hi(*v.add(pos));
                    }
                }
            }
        }
    }
}
#[no_mangle]
pub unsafe extern "C" fn decode(c:*const u16,o:*mut f32){
    for b in 0..1024 {
        for t in 0..16 {
            let row=(t%4*4+t/4)*8;
            for i in 0..8 {
                for h in 0..16 {
                    for j in 0..8 {
                        let x=*c.add(b*16384+t*1024+h*64+i*8+j);
                        *o.add(b*16384+(row+i)*128+h*8+j)=f32::from_bits((x as u32)<<16);
                    }
                }
            }
        }
    }
}
