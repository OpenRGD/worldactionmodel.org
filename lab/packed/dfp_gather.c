/* Local exact feature gather. Arithmetic is the unchanged DNK-001 object. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <time.h>
#include <math.h>
#if __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error Expected little-endian BTR records
#endif
extern int dnk_environment(void);
extern int dnk_dot(const double *,const double *,size_t,double *);
extern int dnk_batch(double *,const double *,size_t,size_t,size_t,double,int);
enum { RECORD=95, MAX_ROWS=2073600, MAX_INDEX=6220800, MAX_SNAP=2400, BATCH=128 };
/* mode 0=transition, 1=direct, 2=risk. table rows: denom then features. */
static size_t dim(int mode){return mode==0?108:mode==1?99:118;}
static size_t heads(int mode){return mode==0?3:mode==1?2:1;}
static size_t table_stride(int mode){return mode==2?119:100;}
static int valid(const unsigned char *spool,size_t bytes,const double *table,size_t table_n,size_t snaps,int mode){
    return dnk_environment() && spool && table && mode>=0 && mode<=2 &&
        bytes>0 && bytes%RECORD==0 && bytes/RECORD<=MAX_ROWS &&
        snaps>0 && snaps<=MAX_SNAP && table_n==snaps*27*table_stride(mode);
}
static int gather(const unsigned char *spool,size_t bytes,const double *table,size_t snaps,uint32_t index,int mode,double *out){
    size_t row=mode==0?index/3:index;
    size_t k=mode==0?index%3:0;
    if(row>=bytes/RECORD)return 2;
    const unsigned char *record=spool+row*RECORD;
    uint32_t obs;int8_t seq[3];double values[11];
    memcpy(&obs,record,4);memcpy(seq,record+4,3);memcpy(values,record+7,88);
    if(obs>=snaps || seq[0]<-1 || seq[0]>1 || seq[1]<-1 || seq[1]>1 || seq[2]<-1 || seq[2]>1)return 2;
    int a=seq[0],b=seq[1],c=seq[2];
    if(mode==0){if(k==0)b=0;if(k<2)c=0;}
    size_t si=(size_t)((a+1)*9+(b+1)*3+c+1);
    const double *base=table+(obs*27+si)*table_stride(mode);
    size_t h=heads(mode),d=dim(mode);
    double *x=out+1+h;
    if(mode==0){
        memcpy(x,base+1,99*sizeof(double));
        double prev[3]={0.,0.,0.};
        if(k)memcpy(prev,values+3*(k-1),3*sizeof(double));
        for(size_t j=0;j<3;j++)x[99+j]=(double)(j==k);
        memcpy(x+102,prev,3*sizeof(double));
        x[105]=(double)(k!=0);x[106]=prev[0]*(double)seq[k];x[107]=prev[1]*(double)seq[k];
        double norm;
        if(dnk_dot(x,x,d,&norm))return 3;
        out[0]=1e-6+norm;
        memcpy(out+1,values+3*k,3*sizeof(double));
    }else{
        out[0]=base[0];memcpy(x,base+1,d*sizeof(double));
        if(mode==1)memcpy(out+1,values+9,2*sizeof(double));else out[1]=values[10];
    }
    if(!isfinite(out[0])||out[0]<=0.)return 3;
    return 0;
}
int dfp_row(const unsigned char *spool,size_t bytes,const double *table,size_t table_n,size_t snaps,uint32_t index,int mode,double *out,size_t out_n){
    if(!out || !valid(spool,bytes,table,table_n,snaps,mode) || out_n!=1+heads(mode)+dim(mode))return 1;
    return gather(spool,bytes,table,snaps,index,mode,out);
}
static uint64_t cpu_ns(void){
    struct timespec t;
    if(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t))return 0;
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}
int dfp_epoch(const unsigned char *spool,size_t bytes,const double *table,size_t table_n,size_t snaps,
              const uint32_t *order,size_t n,int mode,double rate,double *w,size_t w_n,uint64_t *stats){
    if(!valid(spool,bytes,table,table_n,snaps,mode)||!order||!w||!stats||!n||n>MAX_INDEX||w_n!=dim(mode)*heads(mode)||!isfinite(rate)||rate<=0.)return 1;
    const size_t h=heads(mode),d=dim(mode),stride=1+h+d;
    double scratch[BATCH*122];
    stats[0]=stats[1]=stats[2]=0;
    for(size_t off=0;off<n;){
        size_t count=n-off>BATCH?BATCH:n-off;
        uint64_t start=cpu_ns();
        for(size_t j=0;j<count;j++){
            int rc=gather(spool,bytes,table,snaps,order[off+j],mode,scratch+j*stride);
            if(rc)return rc;
        }
        uint64_t mid=cpu_ns();
        int rc=dnk_batch(w,scratch,count,d,h,rate,mode==2);
        if(rc)return 4;
        uint64_t end=cpu_ns();
        if(!start||mid<start||end<mid)return 5;
        stats[0]+=mid-start;stats[1]+=end-mid;stats[2]++;off+=count;
    }
    return 0;
}
