// O mouse no tabuleiro 3D, com os gestos, a esfera de arrasto e os tempos do estilo CAD do FreeCAD.
// Botão do meio move; meio + esquerdo (ou direito) gira em torno do ponto clicado; clique do meio centraliza; roda aproxima no cursor.
// Fora das casas, onde nenhum clique é lance, basta arrastar com um botão só: gira em torno do meio do tabuleiro.
let grip=null,restAt=0,zoomTo=null,flight=0,flightId=0,flightGoal=null
const free3=()=>cfg.free3!==false
const clamp3=z=>Math.max(zoomMin,Math.min(zoomMax,z))
const spotOf=e=>{const r=$('board').getBoundingClientRect();return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height]}
function moving(){
 $('board').classList.add('orbiting');placeBoard(false);paintSoon()
 clearTimeout(restAt);restAt=setTimeout(restView,170)
}
// Parou: camada nítida, marcas de volta ao lugar e vista guardada.
function restView(){
 if(grip||zoomTo||flight){restAt=setTimeout(restView,170);return}
 $('board').classList.remove('orbiting')
 cfg.cam3=[...tilt.R.map(v=>+v.toFixed(5)),...[tilt.zoom,tilt.px,tilt.py,tilt.pz].map(v=>+v.toFixed(4)),+tilt.auto];put('cfg',cfg);draw()
}
// Muda a orientação sem tirar o centro de giro do lugar em que ele aparece.
function reorient(R,c=[4,4,0]){
 const a=project(...c)
 tilt.R=tidy3(R)
 const b=project(...c)
 tilt.px+=a.x-b.x;tilt.py+=a.y-b.y;tilt.pz+=(a.near-b.near)*tilt.zoom
}
// A vista vira um quadrado de -1 a 1. No meio, o mouse corre sobre uma esfera; na beirada, sobre um plano; entre os dois há uma curva suave.
// É o "arcball arredondado" do FreeCAD: no meio o tabuleiro tomba, pela beirada ele roda no próprio plano, e não há salto na passagem.
const wide3=([X,Y])=>[2*(X-room3.l)/(room3.r-room3.l)-1,2*(Y-room3.t)/(room3.b-room3.t)-1]
function onBall(p,c){
 const x=p[0]-c[0],y=p[1]-c[1],d=1.5*Math.hypot(x,y),a=.625
 return [x,y,d>1.5?0:d<12/13?Math.sqrt(1-d*d):a-Math.sqrt((a+1.5-d)*(a-1.5+d))]
}
function dragTurn(a,b,{pivot,hit}){
 if(!free3()){
  // Mesa: o tabuleiro nunca tomba. Para os lados dá a volta; para cima e para baixo muda a altura do olhar.
  const R=tilt.R,turn=Math.atan2(R[3]+R[6],R[4]+R[7])*180/Math.PI,lean=Math.acos(Math.max(-1,Math.min(1,R[8])))*180/Math.PI,k=150/Math.min(room3.r-room3.l,room3.b-room3.t)
  return reorient(pose3(turn-(b[0]-a[0])*k,Math.max(0,Math.min(88,lean-(b[1]-a[1])*k))),pivot)
 }
 // Num ponto do objeto, a esfera se centra nele e gira um pouco mais depressa quanto mais longe do meio da vista.
 const at=project(...pivot),c=hit?wide3([at.x,at.y]):[0,0],p=onBall(wide3(a),c),q=onBall(wide3(b),c),n=[p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0]],s=Math.hypot(...n)
 if(s<1e-9)return
 reorient(mul3(spin3(n.map(v=>v/s),2*(1+Math.hypot(...c))*Math.atan2(s,p[0]*q[0]+p[1]*q[1]+p[2]*q[2])),tilt.R),pivot)
}
// Aproxima mantendo parado o ponto que está sob o cursor.
function zoomAt(z,[X,Y]){
 z=clamp3(z)
 const k=z/tilt.zoom
 tilt.px=X-.5-(X-.5-tilt.px)*k;tilt.py=Y-tilt.mid-(Y-tilt.mid-tilt.py)*k;tilt.pz*=k;tilt.zoom=z
}
// Um pedaço do tabuleiro fica sempre à vista, por mais perto que se chegue.
function keepNear(){
 const m=.42*tilt.zoom
 tilt.px=Math.max(room3.l-.5-m+.1,Math.min(room3.r-.5+m-.1,tilt.px));tilt.py=Math.max(room3.t-tilt.mid-m+.1,Math.min(room3.b-tilt.mid+m-.1,tilt.py))
}
// Só no primeiro giro a partir da vista de frente: o tabuleiro recua um pouco, até caber em qualquer ângulo. Depois o tamanho é de quem usa.
function easeZoom(goal){
 zoomTo={z:goal,t:performance.now()}
 const step=now=>{
  if(!zoomTo)return
  const f=1-Math.exp(-Math.max(1,now-zoomTo.t)/70);zoomTo.t=now
  const left=Math.log(zoomTo.z/tilt.zoom),end=Math.abs(left)<.002
  zoomAt(end?zoomTo.z:tilt.zoom*Math.exp(left*f),[.5+tilt.px,tilt.mid+tilt.py])
  if(end)zoomTo=null
  moving()
  if(!end)requestAnimationFrame(step)
 }
 requestAnimationFrame(step)
}
// Voa até uma vista pelo giro mais curto, em meio segundo, saindo e chegando devagar. Sem outro pedido, o tamanho e o ponto focal ficam como estão.
function flyTo(R,{zoom=tilt.zoom,focus,auto=false}={}){
 const R0=tilt.R,[axis,ang]=axisOf(mul3(R,flip3(R0))),z0=tilt.zoom,f0=focus3(),f1=focus||f0,me=++flightId,t0=performance.now(),ms=matchMedia('(prefers-reduced-motion:reduce)').matches?1:500
 flight=me;flightGoal=R;zoomTo=null
 const step=now=>{
  if(flight!==me)return
  const k=Math.min(1,Math.max(0,(now-t0)/ms)),e=k<.5?4*k**3:1-(2-2*k)**3/2
  Object.assign(tilt,{R:k<1?tidy3(mul3(spin3(axis,ang*e),R0)):R,zoom:k<1?z0*(zoom/z0)**e:zoom})
  setFocus(f0.map((v,i)=>v+(f1[i]-v)*e))
  if(k===1){tilt.auto=auto;flight=0}
  moving()
  if(k<1)requestAnimationFrame(step)
 }
 requestAnimationFrame(step)
}
// Enquanto ninguém mexeu no tamanho nem no lugar, cada vista se ajusta à janela. Depois disso, trocar de vista só gira, como no FreeCAD.
const viewTo=R=>flyTo(R,tilt.auto?{zoom:fitZoom(R),focus:[0,0,0],auto:true}:{})
const toFront=()=>flyTo(front3.R,{zoom:front3.zoom,focus:[0,0,0],auto:true})
const fitView=()=>{const R=flight?flightGoal:tilt.R;flyTo(R,{zoom:fitZoom(R),focus:[0,0,0],auto:true})}
const lensTo=persp=>{cfg.persp3=persp;const near=!askew();setLens();if(near)Object.assign(tilt,front3);moving()}
// Para os testes e para quem chama por ângulo.
function turnTo(turn,lean){Object.assign(tilt,{R:pose3(turn,lean),zoom:turn||lean!==40?roundZoom():front3.zoom,px:0,py:0,pz:0,auto:true});placeBoard();paintSoon()}
const onPart=e=>e.target.closest?.('button,input,a,select,aside,.strip,#eval,#evalPair,#promote,#cube')
const inPane=e=>{const [X,Y]=spotOf(e);return X>room3.l&&X<room3.r&&Y>room3.t&&Y<room3.b}
const live3=()=>in3d()&&!!scene.gl&&!view&&!$('modal').open
// Desloca um ponto da mesa (em casas) por uma distância medida na tela.
function shift3(c,dx,dy,k){const R=tilt.R,m=8/tilt.side/k;return c.map((v,j)=>v+(R[j]*dx+R[j+3]*dy)*m)}
// O ponto do objeto que está sob o cursor: na peça, nas casas ou na moldura. No vazio, o ponto do plano focal.
function pickAt([X,Y]){
 const s=bodiesAt(X,Y,tried?.b||g)[0]
 if(s){
  const [x,y]=xy(s),h=tall3[(tried?.b||g).get(s).type],f=project(x+.5,y+.5),t=project(x+.5,y+.5,h),dx=t.x-f.x,dy=t.y-f.y
  const z=h*Math.max(0,Math.min(1,((X-f.x)*dx+(Y-f.y)*dy)/(dx*dx+dy*dy||1))),p=project(x+.5,y+.5,z)
  return {pivot:shift3([x+.5,y+.5,z],X-p.x,Y-p.y,p.k),hit:true}
 }
 const p=unproject(X,Y,tilt,true)
 if(p.x>-.5&&p.x<8.5&&p.y>-.5&&p.y<8.5)return {pivot:[p.x,p.y,0],hit:true}
 const [u,v,h]=focus3()
 return {pivot:shift3([(u/tilt.side+.5)*8,(v/tilt.side+.5)*8,h/tilt.side*8],X-.5,Y-tilt.mid,tilt.zoom),hit:false}
}
const middle3={pivot:[4,4,0],hit:false}
function mark3(on){
 const d=$('pivot');d.hidden=!on
 if(on){const p=project(...grip.turn.pivot);d.style.left=pct(p.x);d.style.top=pct(p.y)}
 $('desk').dataset.grip=grip?.mode||''
}
function setGrip(mode,at,time,turn){
 grip.mode=mode;grip.turn=turn;grip.since=time;grip.at=at;mark3(mode==='turn')
}
$('front').onclick=()=>toFront()
$('desk').addEventListener('contextmenu',e=>{if(live3()&&inPane(e))e.preventDefault()})
$('desk').addEventListener('mousedown',e=>{if(e.button===1&&live3()&&inPane(e))e.preventDefault()})
$('desk').addEventListener('pointerdown',e=>{
 if(e.pointerType==='touch'||!live3()||!inPane(e)||onPart(e)&&!e.target.closest('#cube'))return
 const cube=e.target.closest('#cube'),mid=e.button===1
 if(!cube&&!mid&&targetSquare(e))return
 if(!mid&&e.button!==0&&e.button!==2)return
 e.preventDefault();e.stopPropagation()
 flight=0;zoomTo=null
 const at=spotOf(e),ctrl=e.button===2&&(e.ctrlKey||e.metaKey)
 grip={id:e.pointerId,x:e.clientX,y:e.clientY,mid,part:cube&&e.target.closest('[data-go]')?.dataset.go,moved:false}
 $('desk').setPointerCapture(e.pointerId)
 if(mid)setGrip('pan',at,e.timeStamp)
 else if(ctrl)setGrip(e.shiftKey?'zoom':'pan',at,e.timeStamp)
 else setGrip('turn',at,e.timeStamp,cube?middle3:e.button===2&&e.shiftKey?pickAt(at):middle3)
},true)
$('desk').addEventListener('pointermove',e=>{
 if(!grip||e.pointerId!==grip.id)return
 const at=spotOf(e)
 if(grip.mid){
  // Com o do meio apertado, o segundo botão gira. Um toque rápido nele passa para o zoom: sobe aproxima, desce afasta.
  const second=e.buttons&3
  if(second&&grip.mode!=='turn'){grip.moved=true;setGrip('turn',at,e.timeStamp,pickAt(at))}
  else if(!second&&grip.mode==='turn')setGrip(e.timeStamp-grip.since<400&&!grip.turned?'zoom':'pan',at,e.timeStamp)
  if(second!==grip.second)grip.turned=false
  grip.second=second
 }
 // Vários eventos podem chegar entre dois quadros: o desenho é um só, com o último.
 if(!grip.moved&&Math.hypot(e.clientX-grip.x,e.clientY-grip.y)<3)return
 if(at[0]===grip.at[0]&&at[1]===grip.at[1])return
 if(grip.mode==='turn'){
  if(tilt.auto&&!zoomTo&&Math.abs(tilt.zoom-roundZoom())>.01)easeZoom(roundZoom())
  dragTurn(grip.at,at,grip.turn);grip.turned=true
 }else if(grip.mode==='zoom'){tilt.auto=false;zoomAt(tilt.zoom*Math.exp((grip.at[1]-at[1])/(room3.b-room3.t)*10),[.5,tilt.mid])}
 else{tilt.px+=at[0]-grip.at[0];tilt.py+=at[1]-grip.at[1];tilt.auto=false}
 grip.moved=true;grip.at=at;if(grip.mode!=='turn')keepNear();moving()
})
for(const n of ['pointerup','pointercancel'])$('desk').addEventListener(n,e=>{
 if(!grip||e.pointerId!==grip.id)return
 const {part,moved,mid,at,since}=grip,done=n==='pointerup'&&!moved
 grip=null;mark3(false)
 if(done&&part)return cubeGo(part,e)
 // Um clique do meio traz aquele ponto para o centro da vista.
 if(done&&mid&&e.timeStamp-since<400){const [x,y,z]=pickAt(at).pivot;flyTo(tilt.R,{focus:[(x/8-.5)*tilt.side,(y/8-.5)*tilt.side,z/8*tilt.side]})}
})
$('desk').addEventListener('dblclick',e=>{if(live3()&&inPane(e)&&!onPart(e)&&!targetSquare(e))toFront()})
$('desk').addEventListener('wheel',e=>{
 // Cada clique da roda aproxima ou afasta o mesmo tanto que no FreeCAD, na hora. O touchpad manda passos menores.
 const d=e.wheelDeltaY?-e.wheelDeltaY/120:e.deltaY/(e.deltaMode===1?3:100)
 // De frente, a roda dentro das casas percorre os lances. Com o tabuleiro girado ou aproximado, ele é um objeto: a roda aproxima em toda parte.
 if(!d||!live3()||!inPane(e)||e.target.closest('aside')||!(e.ctrlKey||e.metaKey)&&(!(askew()&&cfg.wheel3!==false||cfg.wheel===2)&&targetSquare(e)||document.documentElement.scrollHeight>innerHeight+2))return
 e.preventDefault();e.stopPropagation()
 flight=0;zoomTo=null;tilt.auto=false
 zoomAt(tilt.zoom*Math.exp(-.2*Math.max(-4,Math.min(4,d))),spotOf(e));keepNear();moving()
},{capture:true,passive:false})
// As mesmas teclas das vistas do FreeCAD.
document.addEventListener('keydown',e=>{
 const go=['1,-1,1','0,-1,0','0,0,1','1,0,0','0,1,0','0,0,-1','-1,0,0'][/^[0-6]$/.test(e.key)?+e.key:9]
 if(!go||e.ctrlKey||e.altKey||e.metaKey||!live3()||typing(e)||!$('menu').hidden)return
 e.preventDefault();cubeGo(go)
})
