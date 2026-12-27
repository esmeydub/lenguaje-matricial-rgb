#include <stdint.h>
#include <assert.h>
#include <stdio.h>
extern uint64_t add_mrg(uint32_t,uint32_t), mul_mrg(uint32_t,uint32_t);
int main(void){uint32_t v[]={0,1,2,255,4096,65535,16777215};unsigned n=0;for(unsigned i=0;i<7;i++)for(unsigned j=0;j<7;j++){uint64_t a=v[i],b=v[j],r[]={a+b,a*b},got[]={add_mrg(a,b),mul_mrg(a,b)};for(unsigned k=0;k<2;k++){assert((got[k]>>32)==(r[k]>16777215));if(r[k]<=16777215)assert((uint32_t)got[k]==r[k]);n++;}}printf("B016C_NATIVE: PASS cases=%u\n",n);}
