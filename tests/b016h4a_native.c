#include <stdint.h>
#include <stdio.h>
#include <assert.h>
extern uint64_t invoke(uint32_t,uint32_t);
int main(void){
 uint32_t v[]={0,1,2,3,255,256,4096,65535,16777214,16777215,16777216,UINT32_MAX};
 unsigned valid=0,reject=0;
 for(unsigned i=0;i<12;i++)for(unsigned j=0;j<12;j++){
 uint64_t a=v[i],b=v[j],r=0,e=0;
 if(a>16777215||b>16777215)e=3;
 else if(a+1>16777215||a*b>16777215)e=1;
 else if(!b)e=2;
 else r=a==b?1:a<b?a*b:a;
 assert(invoke(a,b)==((e<<32)|r));if(e)reject++;else valid++;
 }
 printf("B016H4A_NATIVE: PASS valid=%u rejected=%u\n",valid,reject);
}
