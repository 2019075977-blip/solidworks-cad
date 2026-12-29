// Optional high-resolution thumbnail, using the same depth buffer and STL as the offline viewer.
"use strict";
const fs=require("node:fs"),zlib=require("node:zlib");
const {renderMesh,decodeParts}=require("../assets/raster.js");
const job=JSON.parse(fs.readFileSync(0,"utf8"));
const parts=decodeParts(job);
const pair=job.items.length>0 && job.items.some(i=>i.explode.some(v=>v!==0));
const W=pair?1480:1100,H=pair?740:690;
const rows=Buffer.alloc((W*3+1)*H);
const sample=2;
const u32=n=>{let buf=Buffer.alloc(4);buf.writeUInt32BE(n);return buf};
function chunk(type,data){
 const body=Buffer.concat([Buffer.from(type),data]);
 return Buffer.concat([u32(data.length),body,u32(zlib.crc32(body))]);
}
function panel(x0,w,amount,elevation){
 const selection=job.items.length?"":job.parts[0].id;
 const y=amount>0?.38:.66;
 const px=renderMesh(job,parts,{W:w*sample,H:H*sample,low:false,scale:1.03,amount:amount,
                   unit:sample,selection,yaw:y,elevation});
 for(let j=0;j<H;j++)for(let i=0;i<w;i++){
  const ix=x0+i;
  const x=(i-w/2)/w,y=(j-H/2)/H;
  const shadow=Math.exp(-x*x*(amount>0?56:24)-Math.pow(y-(amount>0?.39:.33),2)*370)*.12;
  const light=1-shadow-.045*(j/H);
  const paper=[246*light,249*light,252*light];
  let sum=[0,0,0];
  for(let dy=0;dy<sample;dy++)for(let dx=0;dx<sample;dx++){
   const n=((sample*j+dy)*w*sample+sample*i+dx)*4;
   for(let k=0;k<3;k++)sum[k]+=px[n+3]?px[n+k]:paper[k];
  }
  let pos=j*(W*3+1)+ix*3+1;
  for(let k=0;k<3;k++)rows[pos+k]=Math.round(sum[k]/(sample*sample));
 }
}
if(pair){panel(0,859,0,.62);panel(859,W-859,.97,.4)}else panel(0,W,0,.55);
const data=Buffer.concat([Buffer.from("89504e470d0a1a0a","hex"),
 chunk("IHDR",Buffer.concat([u32(W),u32(H),Buffer.from([8,2,0,0,0])])),
 chunk("IDAT",zlib.deflateSync(rows,{level:9})),chunk("IEND",Buffer.alloc(0))]);
fs.writeFileSync(process.argv[2],data,{flag:"wx"});
