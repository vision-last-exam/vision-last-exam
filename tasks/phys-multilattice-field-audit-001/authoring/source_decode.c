#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
int main(){int8_t x; int32_t cur=0; int16_t y; int32_t z; int64_t w; for(int i=0;i<6224001;i++){if(fread(&x,1,1,stdin)!=1)return 1;int64_t d=x;if(x==-128){if(fread(&y,2,1,stdin)!=1)return 1;d=y;if(y==-32768){if(fread(&z,4,1,stdin)!=1)return 1;d=z;if(z==INT32_MIN){if(fread(&w,8,1,stdin)!=1)return 1;d=w;}}}cur+=d;fwrite(&cur,4,1,stdout);}return 0;}
