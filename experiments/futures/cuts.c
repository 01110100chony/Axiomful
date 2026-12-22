/* Fixed four-state threshold kernel for internal forecasts only.
   R and q boxes are packed [world][low/high][row][q,R0,R1,R2,R3].
   All coefficients are bounded by G. 3x3 determinants fit in signed 128 bits.
   Compare nonnegative fractions using two limbs per product, without division. */
#include <stdint.h>
#include <stddef.h>

#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
#define G INT64_C(10000000000)
typedef __int128 I;
typedef unsigned __int128 U;
typedef struct { U high, low; } Product;
typedef struct { int64_t a,b,c,d; } Plane;
typedef struct { I ln,ld,un,ud; } Interval;

static inline Product product(U a, U b) {
    U ah=a>>64, bh=b>>64, al=(uint64_t)a, bl=(uint64_t)b;
    U p=al*bl, m=al*bh+ah*bl+(p>>64);
    return (Product){ah*bh+(m>>64),(m<<64)+(uint64_t)p};
}
static inline int greater(I a, I b, I c, I d) {
    Product x=product(a,d), y=product(c,b);
    return x.high==y.high ? x.low>y.low : x.high>y.high;
}
/* Intersect [0,1] with c*t <= d. Compare only fractions inside [0,1]. */
static inline int add(Interval *t, I c, I d) {
    if(c==0) return d>=0;
    if(c>0) {
        if(d<0) return 0;
        if(d<c && greater(t->un,t->ud,d,c)) { t->un=d; t->ud=c; }
    } else {
        if(d<c) return 0;
        if(d<0 && greater(-d,-c,t->ln,t->ld)) { t->ln=-d; t->ld=-c; }
    }
    return 1;
}
static int decide(const int64_t *r) {
    int64_t lo[5]={0},hi[5]={0};
    for(int i=0;i<20;i++) {
        if(r[i]<0 || r[i]>r[20+i] || r[20+i]>G) return 4;
        lo[i%5]+=r[i]; hi[i%5]+=r[i+20];
    }
    for(int j=0;j<5;j++) if(lo[j]>G || hi[j]<G) return 3;
    Plane p[17]={{-1,0,0,0},{0,-1,0,0},{1,1,1,1}};
    for(int mask=1;mask<15;mask++) {
        int64_t lower[5]={0},upper[5]={0};
        for(int i=0;i<4;i++) if(mask & (1<<i))
            for(int j=0;j<5;j++){ lower[j]+=r[5*i+j]; upper[j]+=r[20+5*i+j]; }
        int64_t demand=G-hi[0]+upper[0];
        if(demand<lower[0]) demand=lower[0];
        for(int j=1;j<5;j++) {
            int64_t cap=G-lo[j]+lower[j];
            if(cap<upper[j]) upper[j]=cap;
        }
        p[mask+2]=(Plane){upper[3]-upper[1],upper[3]-upper[2],
                           upper[3]-upper[4],upper[3]-demand};
    }
    Interval t={0,1,1,1};
    I det[17][17];
    for(int i=0;i<17;i++) {
        Plane v=p[i];
        if(!v.a && !v.b && !add(&t,v.c,v.d)) return 3;
        for(int j=0;j<i;j++) {
            Plane w=p[j];
            I z=(I)v.a*w.b-(I)v.b*w.a;
            det[i][j]=z; det[j][i]=-z;
            if(z || (I)v.a*w.a+(I)v.b*w.b>=0) continue;
            I x=v.a?w.a:w.b, y=v.a?-v.a:-v.b;
            if(x<0){x=-x;y=-y;}
            if(!add(&t,x*v.c+y*w.c,x*v.d+y*w.d)) return 3;
        }
    }
    /* Minimal positive dependencies of three planar normals. */
    for(int i=2;i<17;i++) for(int j=1;j<i;j++) {
        I z=det[i][j];
        if(!z) continue;
        for(int k=0;k<j;k++) {
            I x=det[j][k],y=det[k][i];
            if(!((x>0 && y>0 && z>0)||(x<0 && y<0 && z<0))) continue;
            I c=x*p[i].c+y*p[j].c+z*p[k].c;
            I d=x*p[i].d+y*p[j].d+z*p[k].d;
            if(!add(&t,z>0?c:-c,z>0?d:-d)) return 3;
        }
    }
    if(greater(t.ln,t.ld,t.un,t.ud)) return 3;
    return 4*t.ln>t.ld ? 1 : (4*t.un<=t.ud ? 2 : 0);
}
API void classify_boxes(const int64_t *boxes, size_t n, uint8_t *codes) {
    for(size_t i=0;i<n;i++) codes[i]=(uint8_t)decide(boxes+40*i);
}
