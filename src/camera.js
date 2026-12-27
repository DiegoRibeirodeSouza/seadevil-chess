// A câmera do tabuleiro 3D. R é a orientação (3 x 3, por linhas), com qualquer ângulo; zoom e deslocamento agem depois da projeção, como uma lente.
// Assim aproximar não deforma as peças, e manter um ponto parado sob o cursor é só uma soma.
// A lente padrão é a ortográfica, a mesma do FreeCAD: nada cresce nem encolhe ao girar. A perspectiva fica no menu.
// px, py e pz dizem onde está o ponto focal (o que aparece no meio da vista): é em torno dele que o cubo gira.
// Eixos do tabuleiro: u para a direita, v para quem olha de frente, h para cima. Os da tela: x para a direita, y para baixo, z para fora.
// As ideias (esfera de arrasto, zoom no cursor, centro de giro, vistas animadas, cubo) vêm do estudo da navegação do FreeCAD. O código é próprio.
const tilt={side:.79,mid:.503,depth:2.6,zoom:1,px:0,py:0,pz:0,R:null,auto:true}
const mul3=(a,b)=>[0,3,6].flatMap(i=>[0,1,2].map(j=>a[i]*b[j]+a[i+1]*b[j+3]+a[i+2]*b[j+6]))
const flip3=a=>[a[0],a[3],a[6],a[1],a[4],a[7],a[2],a[5],a[8]]
// Giro de um ângulo em torno de um eixo unitário.
function spin3([x,y,z],a){
 const c=Math.cos(a),s=Math.sin(a),t=1-c
 return [t*x*x+c,t*x*y-s*z,t*x*z+s*y,t*x*y+s*z,t*y*y+c,t*y*z-s*x,t*x*z-s*y,t*y*z+s*x,t*z*z+c]
}
function axisOf(r){
 const a=Math.acos(Math.max(-1,Math.min(1,(r[0]+r[4]+r[8]-1)/2)))
 if(a<1e-6)return [[1,0,0],0]
 let v=[r[7]-r[5],r[2]-r[6],r[3]-r[1]],n=Math.hypot(...v)
 // Meia-volta exata: o eixo sai da coluna mais longa de R + I.
 if(n<1e-4){const c=[0,1,2].map(j=>[r[j]+(j===0),r[j+3]+(j===1),r[j+6]+(j===2)]).sort((p,q)=>Math.hypot(...q)-Math.hypot(...p))[0];v=c;n=Math.hypot(...v)}
 return [v.map(k=>k/n),a]
}
// Muitos giros seguidos acumulam erro: endireita as linhas.
function tidy3(r){
 const n=(a,b,c)=>{const l=Math.hypot(a,b,c);return [a/l,b/l,c/l]}
 const [a,b,c]=n(r[0],r[1],r[2]),d=a*r[3]+b*r[4]+c*r[5],[e,f,g]=n(r[3]-d*a,r[4]-d*b,r[5]-d*c)
 return [a,b,c,e,f,g,b*g-c*f,c*e-a*g,a*f-b*e]
}
// turn dá a volta no tabuleiro; lean é a inclinação: 0 de cima, 90 rente à mesa.
const pose3=(turn,lean)=>mul3(spin3([1,0,0],lean*Math.PI/180),spin3([0,0,1],turn*Math.PI/180))
tilt.R=pose3(0,40)
const front3={...tilt}
// Sem a placa de vídeo, as peças são fotos feitas com perspectiva: aí a lente não muda.
function setLens(){
 const flat=!!scene.gl&&!cfg.persp3
 tilt.depth=front3.depth=flat?1e3:2.6;front3.zoom=flat?1.08:1;tilt.mid=front3.mid=flat?.53:.503
 // A prévia da Aparência não passa por placeBoard: a altura das casas sai daqui, do mesmo centro que a cena usa.
 document.documentElement.style.setProperty('--p-top',((front3.mid-front3.side/2)*100).toFixed(3)+'%')
 document.documentElement.style.setProperty('--p-turn',flat?'rotateX(40deg)':'perspective(260cqw) rotateX(40deg)')
}
const near3=(a,b,e=.004)=>a.every((v,i)=>Math.abs(v-b[i])<e)
// Do tabuleiro (0 a 8 casas, a partir do canto de cima; z é a altura, em casas) para a tela, em frações do lado do quadro.
function project(x,y,z=0,t=tilt){
 const u=(x/8-.5)*t.side,v=(y/8-.5)*t.side,h=z/8*t.side,R=t.R,near=R[6]*u+R[7]*v+R[8]*h,k=t.zoom*t.depth/(t.depth-near)
 return {x:.5+t.px+(R[0]*u+R[1]*v+R[2]*h)*k,y:t.mid+t.py+(R[3]*u+R[4]*v+R[5]*h)*k,k,near}
}
// Da tela para o plano das casas. Fora do alcance (por baixo da mesa ou acima do horizonte), devolve um ponto longe.
function unproject(X,Y,t=tilt,under=false){
 const R=t.R,a=(X-.5-t.px)/t.zoom,b=(Y-t.mid-t.py)/t.zoom,d=t.depth
 const p=R[0]+a*R[6]/d,q=R[1]+a*R[7]/d,r=R[3]+b*R[6]/d,s=R[4]+b*R[7]/d,det=p*s-q*r
 if((under?Math.abs(R[8]):R[8])<.02||Math.abs(det)<1e-6)return {x:-99,y:-99}
 const u=(a*s-q*b)/det,v=(p*b-a*r)/det
 return R[6]*u+R[7]*v>d*.95?{x:-99,y:-99}:{x:(u/t.side+.5)*8,y:(v/t.side+.5)*8}
}
// A área livre em volta do tabuleiro, em frações do lado dele. A cena ocupa tudo, e nada passa para os painéis.
const room3={l:0,t:0,r:1,b:1,W:1}
function measurePane(){
 const b=$('board').getBoundingClientRect(),d=$('desk').getBoundingClientRect(),a=document.querySelector('aside').getBoundingClientRect(),l=$('left').getBoundingClientRect()
 if(!b.width)return
 const wide=getComputedStyle($('desk')).display==='grid',W=b.width
 Object.assign(room3,{W,l:(d.left-b.left)/W,r:((wide?a.left:d.right)-b.left)/W,t:((wide?d.top:l.top)-b.top)/W,b:((wide?d.bottom:l.bottom)-b.top)/W})
 const px=v=>(v*W).toFixed(1)+'px'
 $('board').style.setProperty('--p-clip','inset('+px(room3.t)+' '+px(1-room3.r)+' '+px(1-room3.b)+' '+px(room3.l)+')')
 // O cubo fica no canto de cima da área livre, como no FreeCAD.
 $('board').style.setProperty('--p-cube',px(1-room3.r));$('board').style.setProperty('--p-cubetop',px(room3.t))
 if(scene.gl)Object.assign(scene.gl.canvas.style,{left:px(room3.l),top:px(room3.t),width:px(room3.r-room3.l),height:px(room3.b-room3.t)})
}
// O maior tamanho em que o tabuleiro cabe em qualquer ângulo. Girar não muda o tamanho: é o que deixa o movimento firme.
// Os divisores são o maior alcance medido, do centro até a ponta, em todas as voltas e inclinações.
const roundZoom=()=>Math.min(front3.zoom,Math.min(room3.r-.5,.5-room3.l)/.65,Math.min(room3.b-tilt.mid,tilt.mid-room3.t)/.646)
// O tamanho em que a moldura e as peças cabem numa vista parada.
function fitZoom(R){
 const t={...tilt,R,zoom:1,px:0,py:0};let z=front3.zoom
 for(const [a,b,h] of [[-.5,8.5,-.3],[-.5,8.5,0],[0,8,1.92]])for(const x of [a,b])for(const y of [a,b]){
  const p=project(x,y,h,t),X=p.x-.5,Y=p.y-t.mid
  z=Math.min(z,.97*(X>0?room3.r-.5:.5-room3.l)/Math.max(.05,Math.abs(X)),.97*(Y>0?room3.b-t.mid:t.mid-room3.t)/Math.max(.05,Math.abs(Y)))
 }
 return z
}
// O ponto focal, em coordenadas da mesa (metade do lado = .5), e o caminho de volta.
const focus3=(t=tilt)=>[0,1,2].map(j=>-(t.R[j]*t.px+t.R[j+3]*t.py+t.R[j+6]*t.pz)/t.zoom)
function setFocus([u,v,h],t=tilt){const R=t.R,z=-t.zoom;t.px=z*(R[0]*u+R[1]*v+R[2]*h);t.py=z*(R[3]*u+R[4]*v+R[5]*h);t.pz=z*(R[6]*u+R[7]*v+R[8]*h)}
// As casas acompanham a cena com uma única matriz, que o navegador aplica na placa de vídeo sem refazer a página.
// Em repouso, a camada é refeita no tamanho certo (raster) para as linhas ficarem nítidas.
let raster=1
const zoomMin=.2,zoomMax=12
function placeBoard(rest=true){
 const t=tilt,R=t.R,W=room3.W,D=t.depth*W,X=t.px*W,Y=t.py*W
 if(rest&&raster!==(raster=Math.max(.6,Math.min(3,t.zoom)))||rest){
  const s=$('board').style,w=t.side*raster
  s.setProperty('--p-side',pct(w));s.setProperty('--p-left',pct(.5-w/2));s.setProperty('--p-top',pct(t.mid-w/2));s.setProperty('--p-q',raster)
 }
 const col=(a,b,c)=>[(t.zoom*a-X*c/D)/raster,(t.zoom*b-Y*c/D)/raster,0,-c/D/raster]
 const m='matrix3d('+[...col(R[0],R[3],R[6]),...col(R[1],R[4],R[7]),0,0,1,0,X,Y,0,1].map(v=>+v.toFixed(9)).join()+')'
 for(const id of ['grid','arrows']){const s=$(id).style;s.transform=in3d()&&scene.gl?m:'';s.visibility=in3d()&&scene.gl&&R[8]<=0?'hidden':''}
 if(in3d()&&scene.gl)drawCube(R)
 $('front').hidden=!askew();$('cube').hidden=!in3d()||!scene.gl
}
const askew=()=>!!scene.gl&&in3d()&&!(near3(tilt.R,front3.R)&&Math.abs(tilt.zoom-front3.zoom)<.01&&Math.hypot(tilt.px,tilt.py)<.005)
function loadCamera(){
 const c=cfg.cam3
 setLens();Object.assign(tilt,front3)
 if(scene.gl&&Array.isArray(c)&&c.length===14&&c.every(Number.isFinite))Object.assign(tilt,{R:tidy3(c.slice(0,9)),zoom:Math.max(zoomMin,Math.min(zoomMax,c[9])),px:c[10],py:c[11],pz:c[12],auto:!!c[13]})
}
