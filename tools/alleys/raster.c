// Diagnostic depth buffer. Input corners are divided by depth in screen pixels.
#include <math.h>
#include <stdint.h>
void paint(int w,int h,int n,float *p,uint8_t *rgb,float *depth,uint8_t *out){
    for(int i=0;i<n;i++,p+=9,rgb+=3){
        float ax=p[0],ay=p[1],bx=p[3],by=p[4],cx=p[6],cy=p[7];
        float area=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax);
        if(fabsf(area)<0.001f) continue;
        int left=fmaxf(0,fminf(ax,fminf(bx,cx))),right=fminf(w-1,fmaxf(ax,fmaxf(bx,cx)));
        int top=fmaxf(0,fminf(ay,fminf(by,cy))),bottom=fminf(h-1,fmaxf(ay,fmaxf(by,cy)));
        for(int y=top;y<=bottom;y++)for(int x=left;x<=right;x++){
            float u=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/area;
            float v=((y-ay)*(bx-ax)-(x-ax)*(by-ay))/area;
            if(u<0 || v<0 || u+v>1) continue;
            float z=(1-u-v)*p[2]+u*p[5]+v*p[8];
            int k=y*w+x;
            if(z<=depth[k]) continue;
            depth[k]=z;
            for(int j=0;j<3;j++) out[3*k+j]=rgb[j];
        }
    }
}
