// SPDX-License-Identifier: MIT
// Caller supplies signed values in [-8,7], 2048 x n, and the full packet including headers.
use std::arch::x86_64::_pext_u64;
use std::ptr::{read_unaligned,write_unaligned};

#[no_mangle]
pub unsafe extern "C" fn weights(b:*const u8,p:*mut u8,n:usize,bits:usize){
    assert!((n==640 || n==7680) && (bits==8 || bits==4));
    let blocks=n/32;
    let stride=2048*bits;
    for x in (0..n/8).step_by(8) {
        for y in 0..2048 {
            for j in x..x+8 {
                let v=read_unaligned(b.add(y*n+j*8) as *const u64);
                let dest=p.add((j/blocks+1)*65536+j*stride+y*bits);
                if bits==8 {write_unaligned(dest as *mut u64,v)}
                else {write_unaligned(dest as *mut u32,_pext_u64(v,0x0f0f0f0f0f0f0f0f) as u32)}
            }
        }
    }
}
