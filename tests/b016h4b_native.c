#include <stdint.h>
#include <stdio.h>
#include <assert.h>
extern uint64_t invoke(uint32_t,uint32_t);
int main(void){uint32_t v[]={0,1,2,3,255,256,4096,65535,16777215,16777216,UINT32_MAX};unsigned ok=0,bad=0;
for(unsigned i=0;i<11;i++)for(unsigned j=0;j<11;j++){uint64_t a=v[i],b=v[j],x=0,e=0;if(a>16777215||b>16777215)e=3;else {x=a+b;if(x>16777215)e=1;else {x*=b;if(x>16777215)e=1;else {x*=a;if(x>16777215)e=1;}}}if(e){x=0;bad++;}else ok++;assert(invoke(v[i],v[j])==((e<<32)|x));}
printf("B016H4B_NATIVE: PASS valid=%u rejected=%u\n",ok,bad);}
