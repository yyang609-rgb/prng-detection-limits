/* Run TestU01 SmallCrush on a raw uint32 stream arriving on stdin. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "TestU01.h"

static uint32_t nxt(void){
    static uint32_t buf[1<<16]; static size_t p=0,n=0;
    if(p>=n){ n=fread(buf,4,1<<16,stdin); if(n==0){fprintf(stderr,"stream exhausted\n");exit(2);} p=0; }
    return buf[p++];
}
static unsigned long bits(void *p, void *s){ (void)p;(void)s; return (unsigned long)nxt(); }
static double u01(void *p, void *s){ return bits(p,s)*2.3283064365386963e-10; }
static void wr(void*s){(void)s;}

int main(int argc, char**argv){
    unif01_Gen g;
    g.state=NULL; g.param=NULL;
    g.name = argc>1? argv[1] : "stdin";
    g.GetBits=bits; g.GetU01=u01; g.Write=wr;
    bbattery_SmallCrush(&g);
    return 0;
}
