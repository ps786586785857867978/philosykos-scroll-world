#include <metal_stdlib>
using namespace metal;
struct Cam {float4 eye,r,u,f;};
struct V {float4 p,n,t;};
struct Instance {float4 p,q;};
struct Sky {float4 pos [[position]];float3 dir;};
struct Out {
    float4 pos [[position]];
    float3 P,N;
    float4 t;
    float2 layer [[flat]];
    float2 variation;
};
constexpr sampler photo(address::repeat,filter::linear,mip_filter::linear,max_anisotropy(4));
constexpr sampler blur(address::clamp_to_edge,filter::linear,mip_filter::linear);
constexpr sampler shadow(address::clamp_to_edge,filter::linear,compare_func::less_equal);
constant float3 sun=float3(-.171,.947,.272);
float3 lightCoord(float3 p,int i){
    float3 q=p-float3(0,51,-1);
    if(i==1)return float3(q.x/23,q.y/62,.5-q.z/40);
    return float3(dot(q,float3(.984,.178,0))/28,dot(q,float3(.0485,-.268,.962))/29,.5-dot(q,sun)/176);
}
float3 turn(float3 p,float2 q){return float3(p.x*q.x-p.y*q.y,p.x*q.y+p.y*q.x,p.z);}
vertex float4 depthV(uint vi [[vertex_id]],uint ii [[instance_id]],device V *a [[buffer(0)]],device Instance *inst [[buffer(1)]],constant int& i [[buffer(2)]]){
    Instance b=inst[ii];
    float3 p=b.p.xyz+turn(a[vi].p.xyz*b.p.w,b.q.xy);
    return float4(lightCoord(p,i),1);
}
vertex Sky skyV(uint i [[vertex_id]],constant Cam& c [[buffer(2)]]){
    float2 xy=float2(i==1?3.:-1.,i==2?3.:-1.);
    return {float4(xy,1,1),c.f.xyz+c.r.xyz*xy.x*18/c.eye.w+c.u.xyz*xy.y*10.125/c.eye.w};
}
fragment float4 skyF(Sky s [[stage_in]],texture2d<float> env [[texture(1)]]){
    float3 d=normalize(s.dir);
    float2 uv=float2(.63584+atan2(d.x,d.y)*.15915494,.5-asin(d.z)*.31831);
    float3 sky=env.sample(photo,uv).rgb;
    float haze=1.-smoothstep(.01,.17,d.z);
    float glow=exp(-length(d-float3(-.122,.99,.081))*5.);
    sky=mix(sky,float3(.986,.827,.67),.39*haze);
    return float4(sky+float3(.39,.25,.10)*glow,1);
}
vertex Out worldV(uint vi [[vertex_id]],uint ii [[instance_id]],device V *a [[buffer(0)]],device Instance *inst [[buffer(1)]],constant Cam& c [[buffer(2)]],constant float4* roll [[buffer(4)]]){
    Instance b=inst[ii];
    V v=a[vi];
    float3 p=b.p.xyz+turn(v.p.xyz*b.p.w,b.q.xy);
    if(v.p.w==12 && v.t.w==67){
        float4 P=float4(p,1),N=float4(v.n.xyz,0);
        p=float3(dot(roll[0],P),dot(roll[1],P),dot(roll[2],P));
        v.n.xyz=float3(dot(roll[0],N),dot(roll[1],N),dot(roll[2],N));
    }
    // Only meadow detail thins in the distance. All stones, trees and props
    // are permanent, with visibility resolved by projection and the depth test.
    if(v.p.w>=6 && v.p.w<=10 || v.p.w==13){
        float reach=b.q.w>0.?51.:-b.q.w;
        float fade=smoothstep(reach*.56,reach-.5,distance(c.eye.xy,b.p.xy));
        p.z-=fade*max(0.,p.z-b.p.z+.04);
    }
    float3 d=p-c.eye.xyz;
    float z=dot(d,c.f.xyz);
    float4 projected=float4(dot(d,c.r.xyz)*c.eye.w/18.,dot(d,c.u.xyz)*c.eye.w/10.125,z*1.00013-.025,z);
    return {projected,p,turn(v.n.xyz,b.q.xy),v.t,float2(v.p.w,v.n.w),b.q.zw};
}
float visibility(depth2d<float> sm,float3 c,float bias,float spread){
    if(any(abs(c.xy)>.999))return 1.;
    float2 p=c.xy*float2(.5,-.5)+.5;
    float k=0;
    for(int i=0;i<12;i++){
        float r=sqrt((i+.5)/12.)*spread;
        float a=i*2.399963;
        k+=sm.sample_compare(shadow,p+float2(cos(a),sin(a))*r,c.z-bias);
    }
    return k/12.;
}
fragment float4 worldF(Out o [[stage_in]],constant Cam &c [[buffer(2)]],constant Cam &end [[buffer(3)]],constant float4* roll [[buffer(4)]],
        texture2d_array<float> atlas [[texture(0)]],depth2d<float> sm [[texture(2)]],depth2d<float> top [[texture(3)]],texture2d<float> macro [[texture(4)]]){
    float3 p=o.P,n=normalize(o.N);
    int m=int(o.layer.x+.5);
    float d=distance(p,c.eye.xyz);
    float3 ray=(p-c.eye.xyz)/d;
    float3 albedo=atlas.sample(photo,o.t.xy,uint(o.layer.y+.5)).rgb;
    float3 shadowCoord=lightCoord(p,0);
    float lit=visibility(sm,shadowCoord,.00026,.00033);
    float ambient=visibility(top,lightCoord(p,1),.003,.0056);
    float ndl=dot(n,sun);
    float diff=max(0.,ndl);
    float ao=(.75+.25*ambient)*(.88+.12*n.z);
    float wrap=0.;
    float directional=pow(saturate(dot(ray,sun)),6.);
    if(m==0){
        float3 wild=atlas.sample(photo,o.t.xy*.71,1).rgb;
        float side=smoothstep(.22,.91,o.t.z+wild.r*.26);
        float grass=.5+.3*sin(1.34*p.y+.52*p.x)+.2*sin(2.07*p.x-.38*p.y);
        float3 field=mix(float3(.45,.46,.20),float3(.69,.54,.27),grass);
        albedo=mix(albedo*float3(1.13,1.08,1.01),field*(.4+wild.r*1.44),side);
        ao=.82+.18*ambient;
        diff=(.54+.53*diff)*(.97-.19*side);
    }
    if(m==1 || m==2 || m==16){
        float3 b=atlas.sample(photo,p.xz*float2(.65,.46),2).rgb;
        float3 l=atlas.sample(photo,p.yz*float2(.65,.46),2).rgb;
        float3 bark=mix(b,l,n.x*n.x);
        albedo=mix(bark,clamp(albedo,.24,.63),.28)*float3(1.17,1.03,.86);
        ao*=.97+.16*smoothstep(0.,1.4,o.t.z);
    }
    if(m==3 || m==17){
        diff=abs(ndl)*.64+.11;
        ao=(.71+.29*ambient)*(.89+.11*n.z);
        wrap=.29+.42*directional;
        albedo*=float3(1.08,1.10,.88)*(.98+o.variation.x*.062);

    }
    if(m==4){
        albedo*=float3(.88,.81,1.09);

    }
    if(m==16){
        // Use the tree's bark and lighting all the way through the fork.
        float tip=smoothstep(.57,.98,o.t.w);
        float3 grain=atlas.sample(photo,p.xz*float2(2.,2.8),2).rgb;
        float3 cambium=mix(float3(.305,.264,.198),float3(.416,.412,.161),tip);
        albedo=mix(albedo,cambium*(.53+1.01*grain.r),smoothstep(.12,.95,o.t.w));
        diff+=.17*tip;
        wrap+=.15*tip;
    }
    if(m==17){
        float thin=pow(saturate(1.-abs(n.y)),2.);
        wrap+=.08+.18*thin;
        albedo*=float3(1.09,1.04,.93);
    }
    if(m==18){
        float edge=pow(saturate(1.-abs(dot(n,ray))),2.8);
        float key=saturate(dot(n,normalize(float3(-.84,-.32,.62))));
        float ribs=sin(9.*atan2(p.x-.70,p.y-6.40)+2.*p.z);
        float h=p.x>.827 ? smoothstep(2.403,2.538,p.z) : smoothstep(2.239,2.403,p.z);
        float tone=dot(albedo,float3(.30,.5,.20));
        float flecks=smoothstep(.06,.17,albedo.g-.20-.095*h);
        float3 skin=mix(float3(.244,.182,.250),float3(.319,.248,.322),h);
        skin=mix(skin,float3(.377,.245,.201),smoothstep(.72,1.,h));
        albedo=skin*(.4+1.93*tone+.054*ribs)+.105*flecks;
        ao=.77+.24*n.z;
        ao*=1.-.32*smoothstep(.83,1.,h);
        diff=.05+.71*key;
        wrap=.47*edge+.13*key;
        lit=mix(lit,p.x>.827 ? .56 : .84,.8);
    }
    if(m==5||m==11){ao*=1.18;albedo*=1.19;}
    if(m==0 || m==5 || m==8)ao*=1.-.39*exp(-dot(p.xy-float2(-.83,95.42),p.xy-float2(-.83,95.42))*1.54);
    if(m==6){albedo*=float3(1.07,.77,.66);diff=.37+.6*abs(ndl);wrap=.3;ao=1.;}
    if(m==7){albedo=float3(.82,.625,.30);wrap=.4;diff=.63;}
    if(m==8){
        float q=o.variation.x;
        float topness=saturate(o.t.z);
        albedo=mix(float3(.33,.384,.122),float3(.736,.544,.264),saturate(q+o.t.w-.33));
        albedo*=.78+.4*max(.35,o.variation.y);
        ao*=.54+.65*topness;
        diff=.33+abs(ndl)*.38;
        wrap=.56*topness;
    }
    if(m==9){albedo=float3(.46,.35,.60)*(.77+.27*o.variation.x+.14*abs(n.z));diff=.23+.47*abs(ndl);wrap=.17;}
    if(m==10){albedo=float3(.48,.30,.15);diff=.67;}
    if(m==14){
        albedo=mix(clamp(albedo,.24,.68),atlas.sample(photo,p.xy*1.8,17).rgb,.36)*float3(1.27,1.06,.81);
        diff=.28+.38*max(n.z,0.);
        ao=.86;
    }
    if(m==15){ao=.81;diff=.14+.46*abs(ndl);wrap=.27;}
    if(m==13){albedo=float3(.17,.067,.067);}
    float3 base=albedo*(float3(.72,.764,.86)*ao + float3(.97,.748,.392)*(diff+wrap)*lit);
    base+=float3(.12,.083,.05)*lit*wrap;
    if(m==1 && p.y<8.) {
        float3 delta=(p-float3(.999,7.044,2.812))*float3(6.,4.,6.);
        base*=1.-.49*exp(-dot(delta,delta));
    }
    if(m==5 && p.y>93. && p.y<97.2) {
        float3 grain=atlas.sample(photo,p.xy*1.35+p.z*.21,17).rgb;
        base=mix(base,grain*float3(1.03,.86,.75),.43)*float3(1.,.94,.83);
    }
    if(m==11||m==12){
        // Bake refraction and label detail onto the matching 3D surfaces.
        float3 v=p-end.eye.xyz;
        float2 uv=.5+float2(dot(v,end.r.xyz)*84./36.,-dot(v,end.u.xyz)*84./20.25)/dot(v,end.f.xyz);
        float3 b=macro.sample(blur,uv).rgb;
        float edge=min(min(uv.x,1-uv.x),min(uv.y,1-uv.y));
        if(m==12){
            if(o.t.w==67){
                float key=saturate(dot(n,normalize(float3(-.96,-.24,.82))));
                base=albedo*float3(1.11,1.075,1.09)*(.53+.33*key+.22*n.z);
                base+=pow(saturate(1.+dot(n,ray)),4.)*float3(.29,.215,.12);
            }else base=b;
        }else{
            float3 grain=atlas.sample(photo,p.xy*1.8,17).rgb;
            float3 stone=mix(clamp(albedo,.24,.68),grain,.53)*float3(1.47,1.29,1.10)*(.76+.34*n.z);
            base=mix(stone,b,smoothstep(.0,.095,edge)*(1.-smoothstep(1.7,4.6,d)));
            float3 delta=roll[3].xyz-p;
            float shade=exp(-dot(delta.xy,delta.xy)*640.);
            base*=1.-.74*shade;
        }
    }
    float g=exp(-length(ray-float3(-.122,.99,.081))*4.2);
    float fog=1.-exp(-d*(.0095+.011*g));
    float3 mist=mix(float3(.81,.758,.68),float3(1.19,.96,.62),g);
    base=mix(base,mist,fog);
    base+=float3(.148,.087,.024)*g*g*smoothstep(.75,6.,d);
    float focus=(m==11||m==12||m==14||m==15)?0.:1.;
    return float4(base,focus);
}
