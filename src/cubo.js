// O cubo de navegação, com as mesmas partes, medidas e regras do cubo do FreeCAD: 6 faces, 12 arestas, 8 quinas,
// quatro setas que viram 45 graus, duas que rodam no plano da tela, o ponto que mostra o lado de trás e o menu.
// Aqui os eixos são os do FreeCAD: x para a direita, y para longe de quem olha de frente, z para cima. A peça clicada é o vetor "x,y,z".
const cut3=.12,size3=132,unit3=size3/4.2
const cross3=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
const unit=a=>{const l=Math.hypot(...a);return a.map(v=>v/l)}
// A vista de cada parte, já nos eixos do tabuleiro: linhas direita, baixo e para fora.
function partView(n){
 const out=unit(n),up=n[0]||n[1]?unit([-out[0]*out[2],-out[1]*out[2],1-out[2]*out[2]]):[0,n[2],0],right=cross3(up,out)
 return [[1,right],[-1,up],[1,out]].flatMap(([k,a])=>[k*a[0],-k*a[1],k*a[2]])
}
const parts3=[-1,0,1].flatMap(x=>[-1,0,1].flatMap(y=>[-1,0,1].map(z=>[x,y,z]))).filter(n=>n.some(Boolean)).map(n=>{
 const kind=n.filter(Boolean).length,view=partView(n),add=(...t)=>[0,1,2].map(i=>t.reduce((s,[k,a])=>s+k*a[i],0)),c=cut3
 let pts
 if(kind===3){const x=[-n[1],n[0],0],y=cross3(n,x);pts=[[-2,0],[-1,-1],[1,-1],[2,0],[1,1],[-1,1]].map(([i,j])=>add([1-2*c,n],[i*c,x],[j*c,y]))}
 else if(kind===2){const x=n.map(v=>v?0:1),y=cross3(n,x);pts=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,j])=>add([1-c,n],[i*(1-4*c),x],[j*c,y]))}
 else{const x=[n[1]||n[2],n[0],0],y=cross3(n,x),a=1-2*c,b=1-4*c;pts=[[-a,-b],[-b,-a],[b,-a],[a,-b],[a,b],[b,a],[-b,a],[-a,b]].map(([i,j])=>add([1,n],[i,x],[j,y]))}
 return {n,kind,view,key:n.join(),pts:pts.map(([x,y,z])=>[x,-y,z])}
})
const arrows3=(()=>{
 const at=(p,f)=>p.map(([x,y])=>f(x,y).map(v=>+(v*size3*.005).toFixed(2)).join()).join(' '),tip=[[100,0],[80,-18],[80,18]]
 const roll=[[66.6,-66.6],[58.3,-74],[49.2,-80.3],[39.4,-85.5],[29,-89.5],[25.3,-78.1],[34.3,-74.3],[42.8,-69.9],[50.8,-64.4],[58.1,-58.1],[53.8,-53.8],[74.7,-46.8],[70.7,-70.4]]
 return {N:at(tip,(x,y)=>[y,-x]),S:at(tip,(x,y)=>[y,x]),E:at(tip,(x,y)=>[x,y]),W:at(tip,(x,y)=>[-x,y]),L:at(roll,(x,y)=>[-x,y]),R:at(roll,(x,y)=>[x,y])}
})()
const eighth=Math.PI/4
const steps3={N:[[1,0,0],eighth,'Virar para cima, 45 graus'],S:[[1,0,0],-eighth,'Virar para baixo, 45 graus'],E:[[0,1,0],eighth,'Virar para a direita, 45 graus'],W:[[0,1,0],-eighth,'Virar para a esquerda, 45 graus'],L:[[0,0,1],-eighth,'Rodar para a esquerda, 45 graus'],R:[[0,0,1],eighth,'Rodar para a direita, 45 graus'],back:[[0,1,0],Math.PI,'Ver o lado de trás']}
const sides3=()=>({'0,0,1':'CIMA','0,0,-1':'BAIXO','0,-1,0':flip?'PRETAS':'BRANCAS','0,1,0':flip?'BRANCAS':'PRETAS','1,0,0':'DIREITA','-1,0,0':'ESQUERDA'})
const axes3=[['#d34a4a',[1,0,0]],['#4aa34a',[0,1,0]],['#4a78d3',[0,0,1]]]
function partName(p){
 const s=sides3(),low=k=>s[k].toLowerCase(),[x,y,z]=p.n,from=[y&&low('0,'+y+',0'),x&&low(x+',0,0')].filter(Boolean)
 if(p.kind===1)return 'Ver '+(z>0?'de cima':z<0?'por baixo':y?'do lado das '+from[0]:'pela '+from[0])
 return (p.kind===3?'Vista de quina: ':'Vista de aresta: ')+(z>0?'cima, ':z<0?'baixo, ':'')+from.join(' e ')
}
function buildCube(){
 $('cube').innerHTML='<svg viewBox="-66 -66 132 132" width="132" height="132" aria-hidden="true"><g id="cubeAxes">'+axes3.map(([c])=>'<path stroke="'+c+'"/>').join('')+'</g><g id="cubeFaces">'+parts3.map(p=>'<polygon data-go="'+p.key+'"><title></title></polygon>').join('')+'</g><g id="cubeNames">'+parts3.filter(p=>p.kind===1).map(()=>'<text></text>').join('')+'</g><g class="flat">'+Object.entries(arrows3).map(([k,v])=>'<polygon data-go="'+k+'" points="'+v+'"><title>'+steps3[k][2]+'</title></polygon>').join('')+'<circle data-go="back" cx="57.42" cy="-57.42" r="6.6"><title>'+steps3.back[2]+'</title></circle><g data-go="menu"><title>Opções da vista</title><rect x="33" y="35" width="24" height="24" fill="transparent" stroke="none"/><path d="M44.9 44.9l9.9-4-9.9-3.9-9.9 3.9zM44.9 44.9l-9.9-4v11.9l9.9 4zM44.9 56.8l9.9-4v-11.9l-9.9 4z"/></g></g></svg>'
}
let cubeSaid=''
function drawCube(R){
 if(!$('cubeFaces'))buildCube()
 const x=([a,b,c])=>(R[0]*a+R[1]*b+R[2]*c)*unit3,y=([a,b,c])=>(R[3]*a+R[4]*b+R[5]*c)*unit3,out=([a,b,c])=>R[6]*a-R[7]*b+R[8]*c,names=$('cubeNames').children,faces=$('cubeFaces').children
 if(cubeSaid!==(cubeSaid=String(flip))||!names[0].textContent){const s=sides3();parts3.filter(p=>p.kind===1).forEach((p,i)=>names[i].textContent=s[p.key]);parts3.forEach((p,i)=>faces[i].firstChild.textContent=partName(p))}
 let i=0
 parts3.forEach((p,j)=>{
  const seen=out(p.n)>1e-4,name=p.kind===1&&names[i++]
  faces[j].style.display=seen?'':'none';if(name)name.style.display=seen?'':'none'
  if(!seen)return
  faces[j].setAttribute('points',p.pts.map(q=>x(q).toFixed(2)+','+y(q).toFixed(2)).join(' '))
  if(name){const v=p.view,a=v.slice(0,3),b=v.slice(3,6),n=v.slice(6),u=1/unit3;name.setAttribute('transform','matrix('+[x(a)*u,y(a)*u,x(b)*u,y(b)*u,x(n),y(n)].map(k=>k.toFixed(4)).join()+')')}
 })
 // Os três eixos saem do canto de baixo, à esquerda das brancas, e passam na frente do cubo quando esse canto está à vista.
 let front=false
 axes3.forEach(([,d],k)=>{
  const a=d.map(v=>v?-1.05:-1.1),b=d.map(v=>v?.5:-1.1),q=([m,n,o])=>[m,-n,o]
  $('cubeAxes').children[k].setAttribute('d','M'+x(q(a)).toFixed(2)+' '+y(q(a)).toFixed(2)+'L'+x(q(b)).toFixed(2)+' '+y(q(b)).toFixed(2))
  front||=out(d)<0
 })
 const svg=$('cubeAxes').parentNode;if(front!==(svg.lastElementChild.previousElementSibling===$('cubeAxes')))front?svg.lastElementChild.before($('cubeAxes')):$('cubeFaces').before($('cubeAxes'))
}
// A posição mais próxima da atual entre as que mostram aquela parte: 4 para faces e arestas, 6 para quinas. Assim o clique nunca dá uma volta à toa.
function nearView(p,R=tilt.R){
 const V=p.view,r=R.slice(6),n=V.slice(6),dot=Math.max(-1,Math.min(1,r[0]*n[0]+r[1]*n[1]+r[2]*n[2]))
 let ax=cross3(r,n),l=Math.hypot(...ax)
 if(l<1e-6){ax=R.slice(3,6);l=1}
 // Primeiro encosta a direção do olhar pelo menor giro; depois mede quanto falta no plano da tela.
 const M=mul3(mul3(R,flip3(spin3(ax.map(v=>v/l),Math.acos(dot)))),flip3(V)),a=Math.atan2(M[3],M[0])*180/Math.PI,k=Math.abs(a),f=.001
 const turn=p.kind===3?k<=30+f?0:k<=90+f?60:k<150-f?120:180:k<=45+f?0:k<=135+f?90:180
 return mul3(spin3([0,0,1],Math.sign(a)*turn*Math.PI/180),V)
}
function cubeGo(go,e){
 if(go==='menu')return cubeMenu(e)
 if(steps3[go]){const [axis,a]=steps3[go];return viewTo(tidy3(mul3(spin3(axis,a),flight?flightGoal:tilt.R)))}
 // Com o tabuleiro reto, quinas e arestas levam à vista em pé. Já tombado, vale a posição mais próxima, como no FreeCAD.
 const p=parts3.find(p=>p.key===go),level=Math.abs((flight?flightGoal:tilt.R)[2])<.02&&tilt.R[4]+tilt.R[7]>0
 viewTo(!free3()||level&&p.kind>1?p.view:nearView(p))
}
function cubeMenu(e){
 const r=$('cube').getBoundingClientRect()
 popMenu([{t:'Ortográfica',radio:true,on:!cfg.persp3,run:()=>lensTo(false)},{t:'Perspectiva',radio:true,on:!!cfg.persp3,run:()=>lensTo(true)},null,{t:'Isométrica',k:'0',run:()=>cubeGo('1,-1,1')},{t:'Ajustar à janela',run:fitView},{t:'Voltar de frente',off:!askew(),run:toFront}],e?.clientX??r.right-30,e?.clientY??r.bottom,'Vista 3D')
}
