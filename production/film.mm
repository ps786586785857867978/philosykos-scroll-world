// Offline offscreen rasterizer. Camera and geometry use Blender metres and Z up.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <vector>
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <chrono>
using namespace std;
using Device=id<MTLDevice>;
using Texture=id<MTLTexture>;
using Buffer=id<MTLBuffer>;
using Pipeline=id<MTLRenderPipelineState>;
using Encoder=id<MTLRenderCommandEncoder>;
Device gpu;
id<MTLCommandQueue> queueGPU;
id<MTLLibrary> library;
struct Group {int nv,ni,n;float radius,reach;};
struct Instance {float x,y,z,s,c,b,h,k;};
struct Mesh {Group g; Buffer v,ix,loc;};
vector<Mesh> meshes;
Buffer upload(FILE* fp,size_t n){
    auto b=[gpu newBufferWithLength:n options:MTLResourceStorageModeShared];
    if(!b||fread(b.contents,1,n,fp)!=n)abort();
    return b;
}
void readWorld(const char* path){
    FILE *fp=fopen(path,"rb");if(!fp)abort();
    Group g;
    while(fread(&g,sizeof(g),1,fp)){
        meshes.push_back({g,upload(fp,g.nv*48),upload(fp,g.ni*4),upload(fp,g.n*32)});
    }
    fclose(fp);
}
Texture load(const char *file,int w,int h,bool atlas=false){
    FILE *fp=fopen(file,"rb");if(!fp)abort();
    fseek(fp,0,SEEK_END);int layers=ftell(fp)/(w*h*4);rewind(fp);
    auto desc=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:w height:h mipmapped:YES];
    if(atlas)desc.textureType=MTLTextureType2DArray;
    desc.arrayLength=layers;
    auto tex=[gpu newTextureWithDescriptor:desc];
    vector<unsigned char> data(w*h*4);
    for(int i=0;i<layers;i++){
        if(fread(data.data(),1,data.size(),fp)!=data.size())abort();
        [tex replaceRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0 slice:i withBytes:data.data() bytesPerRow:w*4 bytesPerImage:w*h*4];
    }
    fclose(fp);
    auto cmd=[queueGPU commandBuffer];auto blit=[cmd blitCommandEncoder];
    [blit generateMipmapsForTexture:tex];[blit endEncoding];[cmd commit];
    return tex;
}
Texture target(int w,int h,int samples,bool depth){
    auto desc=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:(depth?MTLPixelFormatDepth32Float:MTLPixelFormatRGBA8Unorm) width:w height:h mipmapped:NO];
    desc.usage=MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
    if(samples>1){desc.textureType=MTLTextureType2DMultisample;desc.sampleCount=samples;}
    desc.storageMode=depth||samples>1?MTLStorageModePrivate:MTLStorageModeShared;
    auto t=[gpu newTextureWithDescriptor:desc];if(!t)abort();return t;
}
Pipeline pipeline(NSString* v,NSString* frag,int samples){
    auto d=[MTLRenderPipelineDescriptor new];
    d.vertexFunction=[library newFunctionWithName:v];
    if(frag){d.fragmentFunction=[library newFunctionWithName:frag];d.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;}
    d.depthAttachmentPixelFormat=MTLPixelFormatDepth32Float;
    d.rasterSampleCount=samples;
    NSError *err=nil;
    auto p=[gpu newRenderPipelineStateWithDescriptor:d error:&err];
    if(!p){NSLog(@"%@",err);exit(1);}
    return p;
}
void draw(Encoder e,float* cam,int pass){
    for(auto& m:meshes){
        auto &g=m.g;
        if(pass && g.reach<=52 && g.radius<1.6f)continue;
        [e setVertexBuffer:m.v offset:0 atIndex:0];
        [e setVertexBuffer:m.loc offset:0 atIndex:1];
        int n=g.n;
        if(!pass && g.radius<100){
            auto *a=(Instance*)m.loc.contents;
            auto visible=[gpu newBufferWithLength:g.n*sizeof(Instance) options:MTLResourceStorageModeShared];
            auto *b=(Instance*)visible.contents;
            n=0;
            for(int j=0;j<g.n;j++){
                float dx=a[j].x-cam[0],dy=a[j].y-cam[1];
                float z=dx*cam[12]+dy*cam[13],x=dx*cam[4]+dy*cam[5];
                if(z<-g.radius || fabs(x)>z*.82+g.radius*1.53 || z>g.reach) continue;
                b[n++]=a[j];
            }
            if(!n)continue;
            [e setVertexBuffer:visible offset:0 atIndex:1];
        }
        [e drawIndexedPrimitives:MTLPrimitiveTypeTriangle indexCount:g.ni indexType:MTLIndexTypeUInt32 indexBuffer:m.ix indexBufferOffset:0 instanceCount:n];
    }
}
int main(int argc,char **argv){@autoreleasepool{
    if(argc<7){fprintf(stderr,"film shader width samples start end step\n");return 2;}
    gpu=MTLCreateSystemDefaultDevice();
    if(!gpu){fprintf(stderr,"No Metal device\n");return 1;}
    queueGPU=[gpu newCommandQueue];
    int w=atoi(argv[2]),h=w*9/16,ms=atoi(argv[3]);
    NSString* src=[NSString stringWithContentsOfFile:[NSString stringWithUTF8String:argv[1]] encoding:NSUTF8StringEncoding error:nil];
    NSError *err=nil;
    library=[gpu newLibraryWithSource:src options:nil error:&err];
    if(!library){NSLog(@"%@",err);return 1;}
    auto sky=pipeline(@"skyV",@"skyF",ms),scene=pipeline(@"worldV",@"worldF",ms),shadow=pipeline(@"depthV",nil,1);
    readWorld("trip/land.bin");readWorld("trip/flowers.bin");readWorld("trip/edge.bin");
    Texture map=load("trip/atlas.bin",1024,1024,true),env=load("trip/sky.bin",4096,2048),plate=load("trip/macro.bin",1600,900);
    auto zState=[MTLDepthStencilDescriptor new];
    zState.depthCompareFunction=MTLCompareFunctionLess;zState.depthWriteEnabled=YES;
    auto writeDepth=[gpu newDepthStencilStateWithDescriptor:zState];
    Texture maps[]={target(6144,6144,1,true),target(2048,4096,1,true)};
    for(int i=0;i<2;i++){
        auto r=[MTLRenderPassDescriptor renderPassDescriptor];
        r.depthAttachment.texture=maps[i];r.depthAttachment.loadAction=MTLLoadActionClear;
        r.depthAttachment.clearDepth=1;r.depthAttachment.storeAction=MTLStoreActionStore;
        auto cmd=[queueGPU commandBuffer];auto e=[cmd renderCommandEncoderWithDescriptor:r];
        [e setDepthStencilState:writeDepth];[e setRenderPipelineState:shadow];
        [e setVertexBytes:&i length:4 atIndex:2];draw(e,nullptr,i+1);
        [e endEncoding];[cmd commit];[cmd waitUntilCompleted];
        if(cmd.error){NSLog(@"%@",cmd.error);return 1;}
    }
    Texture depth=target(w,h,ms,true),color=target(w,h,ms,false),out=ms==1?color:target(w,h,1,false);
    bool extra=getenv("INBETWEEN")!=nullptr;
    const char* track=extra ? (getenv("PORTRAIT")?"trip/micro-p.bin":"trip/micro.bin")
                            : (getenv("PORTRAIT")?"trip/vertical.bin":"trip/camera.bin");
    FILE *file=fopen(track,"rb");
    float path[900][16],motion[47][16],projection[16];
    FILE *calibration=fopen("trip/projection.bin","rb");
    if(!calibration||fread(projection,sizeof(projection),1,calibration)!=1)return 4;
    FILE* shell=fopen("trip/shell.bin","rb");
    if(!shell||fread(motion,sizeof(motion),1,shell)!=1)return 3;
    if(!file||fread(path,sizeof(path),1,file)!=1)return 2;
    vector<unsigned char> pixels(w*h*4);
    auto start=chrono::steady_clock::now();
    for(int i=atoi(argv[4]);i<=atoi(argv[5]);i+=atoi(argv[6])){@autoreleasepool{
        if(i<0||i>899)return 3;
        float *cam=path[i];if(!extra)cam[7]=float(i);
        auto r=[MTLRenderPassDescriptor renderPassDescriptor];
        r.depthAttachment.texture=depth;r.depthAttachment.loadAction=MTLLoadActionClear;r.depthAttachment.clearDepth=1;
        r.depthAttachment.storeAction=MTLStoreActionDontCare;
        auto c=r.colorAttachments[0];c.texture=color;c.loadAction=MTLLoadActionDontCare;
        c.storeAction=ms==1?MTLStoreActionStore:MTLStoreActionMultisampleResolve;
        if(ms!=1)c.resolveTexture=out;
        auto cmd=[queueGPU commandBuffer];auto e=[cmd renderCommandEncoderWithDescriptor:r];
        [e setVertexBytes:cam length:64 atIndex:2];[e setFragmentBytes:cam length:64 atIndex:2];
        int k=clamp(int(cam[7])-816,0,46);
        [e setVertexBytes:motion[k] length:64 atIndex:4];
        [e setFragmentBytes:motion[k] length:64 atIndex:4];
        [e setFragmentBytes:projection length:64 atIndex:3];
        [e setFragmentTexture:map atIndex:0];[e setFragmentTexture:env atIndex:1];
        [e setFragmentTexture:maps[0] atIndex:2];[e setFragmentTexture:maps[1] atIndex:3];
        [e setFragmentTexture:plate atIndex:4];
        [e setRenderPipelineState:sky];[e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
        [e setRenderPipelineState:scene];[e setDepthStencilState:writeDepth];
        draw(e,cam,0);[e endEncoding];[cmd commit];[cmd waitUntilCompleted];
        if(cmd.error){NSLog(@"%@",cmd.error);return 1;}
        [out getBytes:pixels.data() bytesPerRow:w*4 fromRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0];
        if(fwrite(pixels.data(),1,pixels.size(),stdout)!=pixels.size())return 2;
        if(i%20==0) fprintf(stderr,"frame %d, %.2f seconds\n",i,chrono::duration<double>(chrono::steady_clock::now()-start).count());
    }}
    meshes.clear();
}}
