// O tabuleiro 3D. As casas são um plano inclinado pelo CSS. As peças são desenhadas pela placa de vídeo (cena.js) e a vista gira com o mouse.
// Sem placa de vídeo, cada peça é uma imagem de pé, feita no Blender com a câmera a 50 graus: aí a vista fica parada, com o plano a 40.
// Medidas da imagem em casas: 1,6 de largura por 2,4 de altura, com a base no meio da largura e a 79,17% da altura.
const man3={w:1.6,h:2.4,foot:456/576}
// Altura de cada peça, em casas. Serve para saber em que corpo o clique caiu.
const tall3={k:1.92,q:1.64,b:1.5,n:1.32,r:1.1,p:.92}
const in3d=()=>cfg.view===1
// Treze conjuntos têm corpo esculpido. Os demais usam o Staunton. Sem a placa de vídeo, só há fotos dos dois primeiros.
const solid3=['staunton','entalhe','catenaria','nautilus','aurea','fibonacci','cburnett','vapor','marmore','bronze','vivo','barroco','buxo','ebano','jacaranda','brasa','lapis']
const setId=i=>i===6?'cburnett':drawnSets[i-8]?.[1]
const set3d=(style=cfg.pieceStyle)=>{const id=setId(style);return solid3.includes(id)&&(photoSets.includes(id)||id in tones3)?id:solid3[0]}
function spot3(s){
 const [x,y]=xy(s),p=project(x+.5,y+.5),w=man3.w*tilt.side/8*p.k,h=man3.h*tilt.side/8*p.k
 return {left:p.x-w/2,top:p.y-h*man3.foot,w,h,row:y}
}
const pct=v=>+(v*100).toFixed(3)+'%'
function man(s,type,color,extra='',set=set3d()){
 // Com a placa de vídeo, a peça é só um marcador vazio: quem pinta é a cena.
 if(scene.gl)return '<div class="man '+extra+'" data-m="'+s+'" data-p="'+color+type+'"><svg></svg></div>'
 const p=spot3(s)
 return '<div class="man '+extra+'" data-m="'+s+'" data-p="'+color+type+'" style="left:'+pct(p.left)+';top:'+pct(p.top)+';width:'+pct(p.w)+';height:'+pct(p.h)+';z-index:'+(p.row+1)+'">'+photoPiece(photos3.includes(set)?set:'staunton',type,color,'3d')+'</div>'
}
// A peça que está numa casa, no tabuleiro plano ou no 3D.
const manOn=s=>in3d()?$('men').querySelector('[data-m="'+s+'"] svg'):$('grid').querySelector('[data-s="'+s+'"] svg')
function stand(b){
 $('board').classList.toggle('tres',in3d())
 if(!in3d()){if($('men').innerHTML)$('men').innerHTML='';placeBoard();return}
 if(!scene.ready){scene.ready=true;sceneStart();loadCamera();measurePane()}
 if(!$('board').classList.contains('orbiting'))placeBoard()
 $('men').innerHTML=menOf(b)
}
function menOf(b,set=set3d()){
 let html=''
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){const s=sq(x,y),p=b.get(s);if(p)html+=man(s,p.type,p.color,'',set)}
 return html
}
// Os corpos debaixo do cursor, da frente para trás. A cruz do rei é fina: dos lados dela se vê a peça de trás.
function bodiesAt(X,Y,b){
 const all=[]
 // Por baixo da mesa não se joga.
 if(tilt.R[8]<.02)return all
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){
  const s=sq(x,y),p=b.get(s)
  if(!p)continue
  const f=project(x+.5,y+.5),t=project(x+.5,y+.5,tall3[p.type]),dx=t.x-f.x,dy=t.y-f.y
  const k=Math.max(-.08,Math.min(1,((X-f.x)*dx+(Y-f.y)*dy)/(dx*dx+dy*dy||1))),far=Math.hypot(X-f.x-dx*k,Y-f.y-dy*k)
  if(far<tilt.side/8*f.k*(p.type==='k'&&k>.8?.12:.27))all.push([f.near,s])
 }
 return all.sort((a,b)=>b[0]-a[0]).map(a=>a[1])
}
// A casa que a pessoa quis: um lance possível vem primeiro; depois a peça da frente que pode andar; por fim o que ela vê ali.
function square3(X,Y){
 const p=unproject(X,Y),x=Math.floor(p.x),y=Math.floor(p.y),all=bodiesAt(X,Y,tried?.b||g)
 if(x>=0&&x<8&&y>=0&&y<8)all.push(sq(x,y))
 const moves=s=>g.get(s)?.color===mover()&&(canPre()?preMoves(s):g.moves({square:s})).length
 return all.find(s=>legal.some(m=>m.to===s))||all.find(moves)||all[0]||''
}
function glide3(svg,from,dest){
 if(scene.gl){scene.anim={from,dest,t0:performance.now(),hop:svg.parentNode.dataset.p[1]==='n'?22:0};return paintSoon()}
 const a=spot3(from),b=spot3(dest)
 svg.parentNode.style.zIndex=9
 svg.parentNode.animate([{transform:'translate('+(a.left+a.w/2-b.left-b.w/2)/b.w*100+'%,'+((a.top+a.h*man3.foot)-(b.top+b.h*man3.foot))/b.h*100+'%) scale('+a.w/b.w+')'},{transform:'none'}],{duration:150,easing:'ease-out'})
}
function set3dOn(on){
 cfg.view=+on;put('cfg',cfg);select('')
 say(on?'Tabuleiro 3D':'Tabuleiro plano')
}
