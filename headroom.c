/* Parametric LCG modulo 2^b, output = top 32 bits of state. For headroom sweeps. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "TestU01.h"
typedef unsigned __int128 u128;
static int B; static u128 MASK, S, A, C;
static uint32_t nxt(void){
    S = (S*A + C) & MASK;
    return (uint32_t)(S >> (B-32));          /* top 32 bits */
}
static unsigned long bits(void*p,void*s){(void)p;(void)s;return (unsigned long)nxt();}
static double u01(void*p,void*s){return bits(p,s)*2.3283064365386963e-10;}
static void wr(void*s){(void)s;}
int main(int argc,char**argv){
    B = atoi(argv[1]);
    MASK = (B==128)? (u128)-1 : (((u128)1<<B)-1);
    A = ((u128)0x2360ED051FC65DA4ULL<<64 | 0x4385DF649FCCF645ULL) & MASK; /* a = 5 mod 8 */
    A = (A & ~(u128)3) | 1;                   /* force a = 1 mod 4 */
    C = (((u128)0x9E3779B97F4A7C15ULL) | 1) & MASK;
    S = (u128)20260508 & MASK;
    char nm[32]; snprintf(nm,32,"lcg%d",B);
    unif01_Gen g; g.state=NULL;g.param=NULL;g.name=nm;g.GetBits=bits;g.GetU01=u01;g.Write=wr;
    bbattery_SmallCrush(&g); return 0;
}
