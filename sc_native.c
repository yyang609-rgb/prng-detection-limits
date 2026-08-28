#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "TestU01.h"
static int MODE; /* 0 randu 1 lcg32 2 xoshiro+ 3 xoshiro+ reversed */
static uint32_t randu_s=1, lcg_s=20260508;
static uint64_t xs[4];
static uint64_t rotl(uint64_t x,int k){return (x<<k)|(x>>(64-k));}
static uint64_t xo_next(void){
    uint64_t r=xs[0]+xs[3], t=xs[1]<<17;
    xs[2]^=xs[0]; xs[3]^=xs[1]; xs[1]^=xs[2]; xs[0]^=xs[3];
    xs[2]^=t; xs[3]=rotl(xs[3],45); return r;
}
static uint32_t rev32(uint32_t v){
    v=((v>>1)&0x55555555u)|((v&0x55555555u)<<1);
    v=((v>>2)&0x33333333u)|((v&0x33333333u)<<2);
    v=((v>>4)&0x0F0F0F0Fu)|((v&0x0F0F0F0Fu)<<4);
    v=((v>>8)&0x00FF00FFu)|((v&0x00FF00FFu)<<8);
    return (v>>16)|(v<<16);
}
static uint32_t nxt(void){
    if(MODE==0){ randu_s=(uint32_t)((65539ull*randu_s) & 0x7FFFFFFFu); return randu_s; }
    if(MODE==1){ lcg_s=(uint32_t)(1664525u*lcg_s+1013904223u); return lcg_s; }
    static int half=0; static uint64_t cache=0;
    if(!half){ cache=xo_next(); half=1; return MODE==3? rev32((uint32_t)(cache>>32)) : (uint32_t)(cache>>32); }
    half=0; return MODE==3? rev32((uint32_t)cache) : (uint32_t)cache;
}
static unsigned long bits(void*p,void*s){(void)p;(void)s;return (unsigned long)nxt();}
static double u01(void*p,void*s){return bits(p,s)*2.3283064365386963e-10;}
static void wr(void*s){(void)s;}
int main(int argc,char**argv){
    const char*n = argc>1?argv[1]:"randu";
    if(!strcmp(n,"randu"))MODE=0; else if(!strcmp(n,"lcg32"))MODE=1;
    else if(!strcmp(n,"xoshiro256p"))MODE=2; else MODE=3;
    uint64_t seed=20260508ull; for(int i=0;i<4;i++){ seed^=seed<<13; seed^=seed>>7; seed^=seed<<17; xs[i]=seed; }
    if(argc>2 && !strcmp(argv[2],"--dump")){ for(int i=0;i<5;i++) printf("%u\n", nxt()); return 0; }
    unif01_Gen g; g.state=NULL;g.param=NULL;g.name=(char*)n;g.GetBits=bits;g.GetU01=u01;g.Write=wr;
    bbattery_SmallCrush(&g); return 0;
}
