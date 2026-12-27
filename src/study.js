// Annotations belong to a position in the move tree, distinct from engine output.
const marks=['','!','?','!!','??','!?','?!']
const paint={R:'#ff7469',G:'#69e4a9',B:'#7aaeff',Y:'#fac358'}
function setDrawing(a,b,colour){
 const n=path[at],key=a+b
 n.drawings??={}
 if(n.drawings[key]===colour)delete n.drawings[key]
 else n.drawings[key]=colour
 remember();arrows();studyBar()
}
function studyBar(){
 const n=path[at],busy=!!drill||!!puzzle||mode==='play'||!!duel||!!matchClock||!!trial||!!ending||!!quiz||locked
 $('noteBtn').disabled=busy
 $('trainHere').disabled=busy||!!ended||reviewing
 $('clearBtn').hidden=busy||!Object.keys(n.drawings||{}).length
}
$('clearBtn').onclick=()=>{
 const n=path[at],was=n.drawings,after=()=>{remember();arrows();studyBar()}
 edit('apagar desenhos',()=>{delete n.drawings;after()},()=>{n.drawings=was;after()},'Desenhos apagados.')
}
$('noteBtn').onclick=()=>{
 const n=path[at],mark=n.nags?.find(x=>x>0&&x<=6)||0
 modal(at?'Anotar '+local(n.san):'Anotar posição inicial',
 '<label>Seu comentário<textarea id="noteText" placeholder="Qual é a ideia desta posição?">'+esc(n.note||'')+'</textarea></label>'+
 (at?options('glyph','Símbolo',['—','!','?','!!','??','!?','?!'],mark,['Sem símbolo','Bom lance','Erro','Brilhante','Erro grave','Interessante','Duvidoso']):'')+
 '<small>Desenhe com o botão direito. Shift, Ctrl e Alt mudam a cor para verde, azul e amarelo. Repita o desenho para apagá-lo.</small><button class="primary" id="keepNote">Aplicar à posição</button>')
 $('keepNote').onclick=()=>{
  const note=$('noteText').value.trim()
  if(/[{}]/.test(note))return $('dialogTitle').textContent='Remova as chaves { } do comentário'
  const was=[n.note,n.nags],nags=(n.nags||[]).filter(x=>x<1||x>6),code=at?+$('glyph').value:0,apply=(text,list)=>{n.note=text;n.nags=list;remember();historyUI()}
  if(code)nags.unshift(code)
  closeModal();edit('anotação',()=>apply(note,at?nags:n.nags),()=>apply(...was))
 }
}
function plyLabel(i,fen=base){
 let f=fen.split(' '),p=(+f[5]-1)*2+(f[1]==='b'?1:0)+i-1
 return (Math.floor(p/2)+1)+(p%2?'...':'.')
}
function symbols(n){return (n.nags||[]).map(i=>marks[i]||'').join('')}
function addPV(pv){
 const b=new Chess(g.fen()),list=[]
 for(const u of pv){
  const m=b.move(obj(u))
  if(!m)throw Error('Variante incompatível')
  list.push(m)
 }
 if(!list.length)return
 stopAuto();cancelReview()
 let next=path[at],grown=null
 path.length=at+1
 for(const m of list){
  let child=next.kids.find(v=>v.m===coord(m))
  if(!child){child=node(m);next.kids.push(child);grown??=[next,child]}
  next=child;path.push(next)
 }
 while(next.kids.length){next=next.kids[0];path.push(next)}
 if(grown){const [up,child]=grown;track('linha guardada',()=>{up.kids.push(child);show(child)},()=>{up.kids.splice(up.kids.indexOf(child),1);show(up)})}
 go(at)
 say('Linha guardada. Use → para percorrê-la.')
}
function miniBoard(b,last='',turned=flip){
 let html=''
 for(let i=0;i<64;i++){
  const k=turned?63-i:i,s='abcdefgh'[k%8]+(8-(k>>3)),p=b.get(s)
  html+='<div class="sq '+(((k>>3)+k)%2?'dark ':'')+(last.includes(s)?'recent':'')+'">'+(p?piece(p.type,p.color):'')+'</div>'
 }
 return html
}
function showPV(pv){
 const b=new Chess(g.fen())
 let i=0
 modal('Explorar variante','<div class="pvMoves" id="pvMoves"></div><div id="pvTop"></div><div class="mini" id="mini"></div><div id="pvBottom"></div><div class="row pvControls"><button id="pvBack" data-i="ChevronLeft" title="Voltar um lance"></button><span id="pvIndex"></span><button id="pvNext" data-i="ChevronRight" title="Avançar um lance"></button></div><button class="primary" id="insertPV" data-i="Waypoints">Guardar linha no estudo</button>')
 function preview(){
  const pos=new Chess(b.fen())
  let html='',buttons=''
  pv.forEach((m,j)=>{
   const p=pos.move(obj(m))
   if(!p)throw Error('Linha inválida')
   buttons+='<button id="pv'+j+'" class="'+(i===j+1?'active':'')+'">'+local(p.san)+'</button>'
  })
  const v=new Chess(b.fen())
  for(let k=0;k<i;k++)v.move(obj(pv[k]))
  html=miniBoard(v,pv[i-1])
  $('pvTop').innerHTML=pocketNote(v,flip?'w':'b');$('pvBottom').innerHTML=pocketNote(v,flip?'b':'w')
  if(i<pv.length)html+='<svg class="nextArrow" viewBox="0 0 800 800">'+arrow(pv[i].slice(0,2),pv[i].slice(2,4),colors[0],0,v.turn())+'</svg>'
  $('mini').innerHTML=html;$('pvMoves').innerHTML=buttons
  pv.forEach((m,j)=>$('pv'+j).onclick=()=>{i=j+1;preview()})
  $('pvIndex').textContent=i+' / '+pv.length
  $('pvBack').disabled=i===0;$('pvNext').disabled=i===pv.length
 }
 $('pvBack').onclick=()=>{if(i>0){i--;preview()}}
 $('pvNext').onclick=()=>{if(i<pv.length){i++;preview()}}
 $('insertPV').onclick=()=>{closeModal();addPV(pv)}
 preview()
}
