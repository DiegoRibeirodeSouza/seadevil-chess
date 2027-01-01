// SPDX-License-Identifier: GPL-3.0-only
const fs=require("fs"),{execFileSync:run}=require("child_process"),path=require("path")
const N=1280,n=N*N, keys="KQBNRP", root=process.argv[2]||'work/adicao',raw=process.argv[3]||'work/tex/out'
const magick=(args,input)=>run('magick',args,{input,maxBuffer:110000000})
function processGlyph(data,white) {
 const seen=new Uint8Array(n),queue=new Int32Array(n)
 let p=0,q=0,x0=N,y0=N,x1=0,y1=0
 function add(i){if(!seen[i]&&data[4*i+3]<128){seen[i]=1;queue[q++]=i}}
 add(0)
 while(p<q){const i=queue[p++],x=i%N
  if(x)add(i-1);if(x<N-1)add(i+1);if(i>=N)add(i-N);if(i<n-N)add(i+N)
 }
 for(let i=0;i<n;i++){
  let j=4*i, a=data[j+3],x=i%N,y=(i/N)|0
  if(!seen[i]&&a<255 && (white||a===0||!seen[i-1]&&!seen[i+1]&&!seen[i-N]&&!seen[i+N])){
    for(let k=0;k<3;k++)data[j+k]=Math.round(255-a+data[j+k]*a/255)
    data[j+3]=255
  }
  if(a>125){x0=Math.min(x,x0);x1=Math.max(x,x1);y0=Math.min(y,y0);y1=Math.max(y,y1)}
 }
 if(Math.min(x0,y0,N-1-x1,N-1-y1)<8)throw Error('Borda')
 return {data,w:x1-x0+1,h:y1-y0+1,x0,y0}
}
for(const [set,sheet] of Object.entries({alphadia:'tex-2',skaknew:'tex-1',mpchess:'amp'})){
 const dir=path.join(root,'arte/2d',set);fs.mkdirSync(dir,{recursive:true})
 const buf=magick([path.join(raw,sheet+'.png'),'-depth','8','rgba:-'])
 const glyphs={}
 for(let i=0;i<12;i++){
  const data=Buffer.alloc(n*4),off=(Math.floor(i/6)*6*n+i%6*N)*4
  for(let y=0;y<N;y++)buf.copy(data,4*y*N,off+y*24*N,off+y*24*N+4*N)
  glyphs[(i<6?'w':'b')+keys[i%6]]=processGlyph(data,i<6)
 }
 const scale=Math.min(...Object.values(glyphs).map(g=>Math.min(288/g.w,282/g.h)))
 for(let [id,g] of Object.entries(glyphs)){
  const bishop=glyphs[id[0]+'B'],ph=Math.round(bishop.h*scale),isp=id[1]=='P'
  let h=isp?Math.round(.7*ph):Math.round(g.h*scale)
  const w=Math.round(h*g.w/g.h),x=Math.round((320-w)/2),y=isp?Math.round(296-(ph+h)/2):296-h
  console.log(set,id,w,h,x,y)
  magick(['-size',N+'x'+N,'-depth','8','rgba:-','-crop',(g.w+12)+'x'+(g.h+12)+'+'+(g.x0-6)+'+'+(g.y0-6),'+repage','-filter','Lanczos','-resize',(w+4)+'x'+(h+4)+'!','-background','none','-extent','320x320-'+(x-2)+'-'+(y-2),'-strip','-define','webp:lossless=true',path.join(dir,id+'.webp')],g.data)
 }
}
