// Project the visible surfaces in a Cycles depth pass into a moving pinhole camera.
// Depth-buffered splats keep near leaves in front. Fill small disocclusions
// from the more distant side, then filter the colour plate exactly once.
#include <vector>
#include <algorithm>
#include <cmath>
using namespace std;
extern "C" void project(int w,int h, const float* depth,float* map,
                         float focal,float dx,float dy,float dz,float zoom){
  const float cx=.5f*(w-1),cy=.5f*(h-1);
  vector<float> z(w*h,0.f);
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){
    float q=depth[y*w+x];
    float scale=zoom/(1-dz*q);
    float tx=cx+scale*(x-cx-focal*dx*q),ty=cy+scale*(y-cy+focal*dy*q);
    int ix=floorf(tx),iy=floorf(ty);
    if(ix<0||iy<0||ix>=w-1||iy>=h-1)continue;
    int a=iy*w+ix;
    for(int k: {a,a+1,a+w,a+w+1})z[k]=max(z[k],q);
  }
  for(int y=0;y<h;y++){
    int left=-1;
    auto row=z.data()+y*w;
    for(int x=0;x<=w;x++){
      if(x<w && row[x]==0) continue;
      float far=left<0?(x<w?row[x]:.002f):x==w?row[left]:min(row[left],row[x]);
      for(int k=left+1;k<x;k++)row[k]=far;
      left=x;
    }
  }
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){
    const int k=y*w+x;
    float q=z[k], scale=(1-dz*q)/zoom;
    map[2*k]=cx+(x-cx)*scale+focal*dx*q;
    map[2*k+1]=cy+(y-cy)*scale-focal*dy*q;
  }
}
