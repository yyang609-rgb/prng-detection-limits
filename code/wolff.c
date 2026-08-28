/* Wolff cluster Ising simulator. Random numbers arrive as raw uint32 on stdin,
   so the generator under test is whatever NumPy bit generator feeds the pipe. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>

#define BUFN (1<<20)
static uint32_t buf[BUFN];
static size_t bpos = 0, bfill = 0;

static inline uint32_t nxt(void){
    if (bpos >= bfill){
        bfill = fread(buf, sizeof(uint32_t), BUFN, stdin);
        if (bfill == 0){ fprintf(stderr,"stream exhausted\n"); exit(2); }
        bpos = 0;
    }
    return buf[bpos++];
}
/* unbiased integer in [0,n) */
static inline uint32_t below(uint32_t n){
    uint32_t t = (uint32_t)((0x100000000ULL) % (uint64_t)n);
    uint32_t r;
    do { r = nxt(); } while (r < t);
    return r % n;
}

int main(int argc, char**argv){
    if (argc < 6){ fprintf(stderr,"usage: wolff L therm meas outfile beta\n"); return 1; }
    int L = atoi(argv[1]);
    long therm = atol(argv[2]);
    long meas  = atol(argv[3]);
    const char* out = argv[4];
    double beta = atof(argv[5]);
    int N = L*L;

    double p_add = 1.0 - exp(-2.0*beta);
    uint32_t thresh = (uint32_t)(p_add * 4294967296.0);

    signed char *s = malloc(N);
    int *stack = malloc(sizeof(int)*N);
    double *Es = malloc(sizeof(double)*meas);
    for (int i=0;i<N;i++) s[i] = 1;

    for (long sweep = 0; sweep < therm + meas; sweep++){
        int k = (int)below((uint32_t)N);
        signed char old = s[k];
        int sp = 0;
        s[k] = -old; stack[sp++] = k;
        while (sp){
            int cur = stack[--sp];
            int x = cur % L, y = cur / L;
            int nb[4];
            nb[0] = ((x+1)%L) + y*L;
            nb[1] = ((x-1+L)%L) + y*L;
            nb[2] = x + ((y+1)%L)*L;
            nb[3] = x + ((y-1+L)%L)*L;
            for (int d=0; d<4; d++){
                int nn = nb[d];
                if (s[nn] == old && nxt() < thresh){ s[nn] = -old; stack[sp++] = nn; }
            }
        }
        if (sweep >= therm){
            long sum = 0;
            for (int y=0;y<L;y++){
                for (int x=0;x<L;x++){
                    int i = x + y*L;
                    sum += (long)s[i] * (long)s[((x+1)%L) + y*L];
                    sum += (long)s[i] * (long)s[x + ((y+1)%L)*L];
                }
            }
            Es[sweep-therm] = -(double)sum / (double)N;
        }
    }
    FILE*f = fopen(out,"wb");
    fwrite(Es, sizeof(double), meas, f);
    fclose(f);
    return 0;
}
