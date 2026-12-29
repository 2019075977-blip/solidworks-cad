function decodeParts(job){
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
return new Map(job.parts.map(p=>{
 const [raw,faces,lines]=p.mesh.map(bytes),dv=new DataView(raw.buffer);
 const P=new Float32Array(raw.length/18*6);
 for(let k=0;k<raw.length/18;k++)for(let j=0;j<3;j++){
  P[6*k+j]=dv.getFloat32(k*18+4*j,true);
  P[6*k+j+3]=dv.getInt16(k*18+12+2*j,true)/32767;
 }
 const rgb=p.color.slice(1).match(/../g).map(x=>parseInt(x,16));
 return [p.id,{...p,P,faces:new Uint32Array(faces.buffer),edges:new Uint32Array(lines.buffer),rgb}];
}));
}
function renderMesh(job,parts,opt){
 const {selection,amount,yaw,elevation,scale,low,W,H,unit=1}=opt;
function instances(){
 return selection?[{part:selection,angle:0,xyz:[0,0,0],explode:[0,0,0]}]:job.items
}
// Orthographic projection with a software depth buffer also works without WebGL.

 const col=new Uint8ClampedArray(W*H*4),zbuf=new Float32Array(W*H).fill(-1e20);
 const ca=Math.cos(yaw),sa=Math.sin(yaw),se=Math.sin(elevation),ce=Math.cos(elevation);
 const drawables=[];let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
 for(const inst of instances()){
  const shape=parts.get(inst.part),P=shape.P,V=new Float32Array(P.length/6*4);
  const a=inst.angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
  const [tx,ty,tz]=inst.xyz.map((v,i)=>v+amount*inst.explode[i]);
  for(let j=0,k=0;j<P.length;j+=6,k+=4){
   const x=P[j]*c-P[j+1]*s+tx,y=P[j]*s+P[j+1]*c+ty,z=P[j+2]+tz;
   const u=x*ca+y*sa,v=-x*sa+y*ca,w=-(v*se+z*ce);
   V[k]=u;V[k+1]=w;V[k+2]=-v*ce+z*se;
   x0=Math.min(x0,u);x1=Math.max(x1,u);y0=Math.min(y0,w);y1=Math.max(y1,w);
   const a1=P[j+3]*c-P[j+4]*s,a2=P[j+3]*s+P[j+4]*c,b=P[j+5],nx=a1*ca+a2*sa,ny=-a1*sa+a2*ca;
   const Y=ny*se+b*ce,Z=-ny*ce+b*se;
   const diffuse=Math.max(0,-.52*nx+.73*Y+.44*Z);
   const spec=Math.pow(Math.max(0,-.52*nx-.31*Y+.795*Z),36);
   const rim=Math.pow(Math.max(0,.85*nx-.21*Y+.48*Z),20);
   V[k+3]=.53+.63*diffuse+.09*Math.max(0,nx)+.11*Math.max(0,Z)+.42*spec+.28*rim;
  }
  drawables.push({shape,V})
 }
 const mag=Math.min(.83*W/Math.max(.1,x1-x0),.79*H/Math.max(.1,y1-y0))*scale;
 for(const {shape,V} of drawables){
  for(let j=0;j<V.length;j+=4){V[j]=(V[j]-(x0+x1)/2)*mag+W/2;V[j+1]=(V[j+1]-(y0+y1)/2)*mag+H/2;V[j+2]*=mag}
  const [R,G,B]=shape.rgb,F=shape.faces;
  for(let t=0;t<F.length;t+=3){
   const a=F[t]*4,b=F[t+1]*4,c=F[t+2]*4;
   const ax=V[a],ay=V[a+1],bx=V[b],by=V[b+1],cx=V[c],cy=V[c+1],area=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax);
   if(area>=-.0001)continue;
   const l=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),r=Math.min(W-1,Math.floor(Math.max(ax,bx,cx)));
   const start=Math.max(0,Math.ceil(Math.min(ay,by,cy))),end=Math.min(H-1,Math.floor(Math.max(ay,by,cy)));
   const dx=(by-cy)/area,dy=(cx-bx)/area,ex=(cy-ay)/area,ey=(ax-cx)/area;
   for(let y=start;y<=end;y++){
    let u=dx*(l-cx)+dy*(y-cy),v=ex*(l-cx)+ey*(y-cy);
    for(let x=l;x<=r;x++,u+=dx,v+=ex){
     let w=1-u-v;if(u<-.00001||v<-.00001||w<-.00001)continue;
     let h=u*V[a+2]+v*V[b+2]+w*V[c+2],i=y*W+x;
     if(h<zbuf[i])continue;
     zbuf[i]=h;let light=u*V[a+3]+v*V[b+3]+w*V[c+3],q=i*4;
     let glow=Math.max(0,light-1.08)*51;
     col[q]=R*light+glow;col[q+1]=G*light+glow;col[q+2]=B*light+glow;col[q+3]=255;
    }
   }
  }
 }
 if(!low){
  // Small screen-space contact shadows and silhouettes; do not draw hidden edges.
  let rad=Math.ceil(2.5*unit);
  for(let y=rad;y<H-rad;y++)for(let x=rad;x<W-rad;x++){
   let i=y*W+x,z=zbuf[i];if(z<-1e15)continue;
   let dim=1;
   if(zbuf[i-1]<z-5||zbuf[i+1]<z-5||zbuf[i-W]<z-5||zbuf[i+W]<z-5)dim=.72;
   const nearby=Math.max(zbuf[i-rad],zbuf[i+rad],zbuf[i-rad*W],zbuf[i+rad*W]);
   dim*=1-.18*Math.max(0,Math.min(1,((nearby-z)/rad-1.8)/4));
   col[i*4]*=dim;col[i*4+1]*=dim;col[i*4+2]*=dim;
  }
 }
 for(const {shape,V} of drawables){
  const E=shape.edges;
  for(let i=0;i<E.length;i+=2){
   let a=4*E[i],b=4*E[i+1],n=Math.ceil(Math.max(Math.abs(V[a]-V[b]),Math.abs(V[a+1]-V[b+1])));
   for(let j=0;j<=n;j++){
    let u=j/(n||1),v=1-u,x=Math.round(u*V[a]+v*V[b]),y=Math.round(u*V[a+1]+v*V[b+1]);
    if(x<0||y<0||x>=W||y>=H)continue;
    let k=y*W+x;if(zbuf[k]>u*V[a+2]+v*V[b+2]+1.2)continue;
    k*=4;col[k]=shape.rgb[0]*.41;col[k+1]=shape.rgb[1]*.41;col[k+2]=shape.rgb[2]*.41;col[k+3]=255;
   }
  }
 }
 return col;
}
if(typeof module!=="undefined" && module.exports)module.exports={renderMesh,decodeParts};
