#include <stdint.h>
#include <assert.h>
#include <stdio.h>
extern uint64_t mrg14(uint32_t,uint32_t),mrg15(uint32_t,uint32_t),mrg16(uint32_t,uint32_t),mrg17(uint32_t,uint32_t);
int main(void){uint32_t v[]={0,1,2,255,4096,65535,8388608,16777215};unsigned n=0,ok=0,overflow=0,zero=0;for(unsigned i=0;i<8;i++)for(unsigned j=0;j<8;j++){uint32_t a=v[i],b=v[j];int c[]={a==b,a!=b,a<b,a>b};uint64_t got[]={mrg14(a,b),mrg15(a,b),mrg16(a,b),mrg17(a,b)};for(unsigned k=0;k<4;k++){unsigned status=0;uint64_t result=0;if(c[k]){result=(uint64_t)a+b;if(result>16777215)status=1;}else if(!b)status=2;else result=a/b;assert((got[k]>>32)==status);if(!status){assert((uint32_t)got[k]==result);ok++;}else if(status==1)overflow++;else zero++;n++;}}printf("B016D_NATIVE: PASS cases=%u valid=%u overflow=%u division_zero=%u\n",n,ok,overflow,zero);}
