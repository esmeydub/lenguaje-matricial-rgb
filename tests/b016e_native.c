#include <stdint.h>
#include <assert.h>
#include <stdio.h>
extern uint64_t mrg_loop(uint32_t,uint32_t);
int main(void){uint32_t a[]={0,1,2,255,4096,65535,8388608,16777215,16777216,UINT32_MAX};uint32_t n[]={0,1,2,3,255,4095,4096,4097,UINT32_MAX};unsigned ok=0,ov=0,lim=0;for(unsigned i=0;i<10;i++)for(unsigned j=0;j<9;j++){uint64_t r=(uint64_t)a[i]*n[j];unsigned s=(a[i]>16777215||n[j]>4096)?3:r>16777215?1:0;uint64_t got=mrg_loop(a[i],n[j]);assert(got>>32==s);assert((uint32_t)got==(s?0:r));if(s==0)ok++;else if(s==1)ov++;else lim++;}printf("B016E_NATIVE: PASS cases=90 valid=%u overflow=%u limit=%u\n",ok,ov,lim);}
