// Montar uma posição com as peças na mão, e levar o tabuleiro para fora como imagem.
let ed=null
function openEditor(fen=''){
 if(busyLive()||locked)return
 if(trial)return say('Encerre o treino antes de montar uma posição.')
 if(!ed||fen){const [layout,turn,castle,ep,half,full]=(fen||g.fen()).split(' ');ed={at:readLayout(layout.replace(/\[.*/,'')),hand:readHand(layout),turn,castle,ep,flip,tool:null,half:fen||!at?half:'0',full:fen||!at?full:'1'}}
 const pal=c=>'<div class="edSet">'+[...'kqrbnp'].map(t=>'<button type="button" data-tool="'+c+t+'" title="'+(ingles?cn(c)+' '+edNames[t].toLowerCase():edNames[t]+(c==='w'?' branc':' pret')+('qrp'.includes(t)&&t!=='p'?'a':'o'))+'">'+piece(t,c)+'</button>').join('')+'</div>'
 page('editor','Montar posição','<div class="edit"><section>'+pal('b')+'<div class="mini" id="edBoard"></div>'+pal('w')+'</section>'+
  '<section class="panel"><p id="edTip" class="soft"></p><div class="row"><button type="button" class="secondary" data-tool="" data-i="ArrowUpRight">Mover</button><button type="button" class="secondary" data-tool="x" data-i="Trash2">Apagar</button><button class="secondary" id="edFlip" data-i="ArrowDownUp">Virar</button></div>'+
  '<div class="row"><button class="secondary" id="edClear">Limpar</button><button class="secondary" id="edStart">Posição inicial</button></div>'+
  options('edKind','Variante',['Xadrez comum','Crazyhouse'],+!!ed.hand)+'<div id="edHands"><p class="soft">Bolsos: clique para pôr uma peça, botão direito para tirar.</p>'+[...'wb'].map(c=>'<div class="pocket edit">'+[...'pnbrq'].map(t=>'<button type="button" data-hand="'+c+t+'" aria-label="'+edNames[t]+' no bolso das '+cnl(c)+'">'+piece(t,c)+'<b>0</b></button>').join('')+'</div>').join('')+'</div>'+
  options('edTurn','Quem joga',['Brancas','Pretas'],ed.turn==='b'?1:0)+
  '<fieldset class="choice"><legend>Ainda podem rocar</legend><div class="edCastle">'+[['K','Brancas, O-O'],['Q','Brancas, O-O-O'],['k','Pretas, O-O'],['q','Pretas, O-O-O']].map(([k,t])=>'<label class="keep"><input type="checkbox" data-castle="'+k+'">'+t+'</label>').join('')+'</div></fieldset>'+
  '<label id="edEpBox">Captura en passant possível em<select id="edEp"></select></label>'+
  '<label>Posição em FEN<input id="edFen" spellcheck="false" autocomplete="off"></label><p id="edWhy" class="warn" role="status"></p>'+
  '<div class="row"><button class="primary" id="edGo" data-i="ChartNoAxesCombined">Analisar</button><button class="secondary" id="edPlay" data-i="Swords">Jogar daqui</button></div></section></div>',()=>openEditor())
 $('edKind').onchange=()=>{ed.hand=+$('edKind').value?ed.hand||readHand('[]'):null;drawEditor()}
 for(const b of $('pageBody').querySelectorAll('[data-hand]')){
  const [c,t]=b.dataset.hand,add=n=>{const v=ed.hand[c][t]+n;if(v>=0&&v<=16)ed.hand[c][t]=v;drawEditor()}
  b.onclick=()=>add(1);b.oncontextmenu=e=>{e.preventDefault();add(-1)}
 }
 $('edTurn').onchange=()=>{ed.turn=+$('edTurn').value?'b':'w';ed.ep='-';drawEditor()}
 $('edClear').onclick=()=>{ed.at={};if(ed.hand)ed.hand=readHand('[]');ed.castle=ed.ep='-';ed.half='0';ed.full='1';drawEditor()}
 $('edStart').onclick=()=>{ed={...ed,at:readLayout(start.split(' ')[0]),hand:ed.hand&&readHand('[]'),turn:'w',castle:'KQkq',ep:'-',half:'0',full:'1'};choose('edTurn',0)}
 $('edFlip').onclick=()=>{ed.flip=!ed.flip;drawEditor()}
 $('edEp').onchange=()=>{ed.ep=$('edEp').value;drawEditor()}
 for(const c of $('pageBody').querySelectorAll('[data-castle]'))c.onchange=()=>{const k=c.dataset.castle,old=ed.castle.replace('-','');ed.castle=[...'KQkq'].filter(x=>x===k?c.checked:old.includes(x)).join('')||'-';drawEditor()}
 $('edFen').oninput=()=>{
  const [layout,turn,castle,ep,half='0',full='1']=casaFen($('edFen').value).trim().split(/\s+/),at=readLayout((layout||'').replace(/\[.*/,'')),hand=readHand(layout||'')
  if(!at)return void($('edWhy').textContent='Esta FEN não está completa.',$('edGo').disabled=$('edPlay').disabled=true)
  if(!!hand!==!!ed.hand){$('edKind').value=hand?'1':'0';for(const b of $('pageBody').querySelectorAll('[data-for=edKind]'))b.setAttribute('aria-pressed',b.value===$('edKind').value)}
  ed={...ed,at,hand,half:/^\d{1,3}$/.test(half)?half:'0',full:/^[1-9]\d{0,3}$/.test(full)?full:'1',turn:turn==='b'?'b':'w',castle:/^[KQkq]+$/.test(castle)?castle:'-',ep:/^[a-h][36]$/.test(ep)?ep:'-'}
  const caret=$('edFen').selectionStart,text=$('edFen').value
  $('edTurn').value=ed.turn==='b'?'1':'0'
  for(const b of $('pageBody').querySelectorAll('[data-for=edTurn]'))b.setAttribute('aria-pressed',b.value===$('edTurn').value)
  drawEditor();$('edFen').value=text;$('edFen').setSelectionRange(caret,caret)
 }
 for(const b of $('pageBody').querySelectorAll('[data-tool]')){
  const t=b.dataset.tool
  // O segundo clique na mesma peça volta para a mão. Arrastar leva direto ao tabuleiro.
  b.onclick=e=>{if(ed.dragged){ed.dragged=false;return}ed.tool=t&&ed.tool!==t?t:null;drawEditor()}
  if(t.length===2)b.onpointerdown=e=>carry(e,{color:t[0],type:t[1]})
 }
 $('edBoard').onpointerdown=e=>{
  const s=edSquare(e);if(!s)return
  e.preventDefault()
  if(e.button===2)return
  if(!ed.tool){const p=ed.at[s];if(p)carry(e,p,s);return}
  const p=ed.tool==='x'?null:{color:ed.tool[0],type:ed.tool[1]},was=ed.at[s]
  put1(s,p&&was&&was.type===p.type&&was.color===p.color?null:p)
 }
 $('edBoard').oncontextmenu=e=>{e.preventDefault();const s=edSquare(e);if(s)put1(s,null)}
 $('edGo').onclick=()=>{const fen=checkFen(edFen()),turned=ed.flip;ed=null;setup(fen,[],{flip:turned})}
 $('edPlay').onclick=()=>{const fen=checkFen(edFen()),turned=ed.flip;ed=null;setup(fen,[],{flip:turned});newGame();choose('pos',1);choose('side',g.turn()==='b'?1:0)}
 drawEditor()
}
const edNames={k:'Rei',q:'Dama',r:'Torre',b:'Bispo',n:'Cavalo',p:'Peão'}
// Bolsos escritos entre colchetes na FEN. Sem colchetes, não há bolso: é xadrez comum.
function readHand(layout){
 const m=/\[(.*)\]/.exec(layout);if(!m)return null
 const hand={w:{p:0,n:0,b:0,r:0,q:0},b:{p:0,n:0,b:0,r:0,q:0}}
 for(const c of m[1])if(/[pnbrq]/i.test(c))hand[c<'a'?'w':'b'][c.toLowerCase()]++
 return hand
}
function readLayout(layout){
 const rows=layout.split('/'),at={}
 if(rows.length!==8)return null
 for(let y=0;y<8;y++){
  let x=0
  for(const c of rows[y]){
   if(/[1-8]/.test(c))x+=+c
   else if(c==='~'&&x&&at['abcdefgh'[x-1]+(8-y)])at['abcdefgh'[x-1]+(8-y)].made=true
   else if(/[pnbrqk]/i.test(c)&&x<8)at['abcdefgh'[x++]+(8-y)]={type:c.toLowerCase(),color:c===c.toLowerCase()?'b':'w'}
   else return null
  }
  if(x!==8)return null
 }
 return at
}
const put1=(s,p)=>{if(p)ed.at[s]=p;else delete ed.at[s];drawEditor()}
function edSquare(e){
 const r=$('edBoard').getBoundingClientRect(),x=Math.floor((e.clientX-r.left)/r.width*8),y=Math.floor((e.clientY-r.top)/r.height*8)
 return x<0||y<0||x>7||y>7?'':ed.flip?'abcdefgh'[7-x]+(y+1):'abcdefgh'[x]+(8-y)
}
const isAt=(s,t,c)=>ed.at[s]?.type===t&&ed.at[s].color===c
const mayCastle=k=>{const c=k<'a'?'w':'b',row=c==='w'?'1':'8';return isAt('e'+row,'k',c)&&isAt((k.toLowerCase()==='k'?'h':'a')+row,'r',c)}
// Casas onde a captura en passant faz sentido: o peão acabou de andar duas e há quem o capture.
function edPassing(){
 const mine=ed.turn,his=opp(mine),[now,mid,from]=mine==='w'?['5','6','7']:['4','3','2']
 return [...'abcdefgh'].filter((f,i)=>isAt(f+now,'p',his)&&!ed.at[f+mid]&&!ed.at[f+from]&&['abcdefgh'[i-1],'abcdefgh'[i+1]].some(n=>n&&isAt(n+now,'p',mine))).map(f=>f+mid)
}
function edFen(){
 let layout=''
 for(let y=8;y;y--){
  let gap=0
  for(const f of 'abcdefgh'){const p=ed.at[f+y];if(!p)gap++;else{layout+=(gap||'')+(p.color==='w'?p.type.toUpperCase():p.type)+(ed.hand&&p.made?'~':'');gap=0}}
  layout+=(gap||'')+(y>1?'/':'')
 }
 if(ed.hand)layout+='['+[...'wb'].map(c=>[...'qrbnp'].map(t=>(c==='w'?t.toUpperCase():t).repeat(ed.hand[c][t])).join('')).join('')+']'
 return [layout,ed.turn,[...'KQkq'].filter(k=>ed.castle.includes(k)&&mayCastle(k)).join('')||'-',edPassing().includes(ed.ep)?ed.ep:'-',ed.half||'0',ed.full||'1'].join(' ')
}
function edWrong(){
 const all=Object.entries(ed.at)
 for(const [c,name] of [['w','brancas'],['b','pretas']]){
  const mine=all.filter(([,p])=>p.color===c),kings=mine.filter(([,p])=>p.type==='k').length
  if(!kings)return 'Falta o rei das '+name+'.'
  if(kings>1)return 'As '+name+' têm mais de um rei.'
  if(!ed.hand&&mine.length>16||!ed.hand&&mine.filter(([,p])=>p.type==='p').length>8)return 'As '+name+' têm peças demais.'
 }
 if(ed.hand&&all.length+[...'wb'].reduce((n,c)=>n+Object.values(ed.hand[c]).reduce((a,b)=>a+b),0)>32)return 'São mais de 32 peças, contando os bolsos.'
 if(all.some(([s,p])=>p.type==='p'&&/[18]/.test(s[1])))return 'Peão não pode ficar na primeira nem na última fileira.'
 try{checkFen(edFen())}catch{return 'O rei das '+cnl(opp(ed.turn))+' está em xeque, mas quem joga são as '+cnl(ed.turn)+'.'}
 return ''
}
function drawEditor(){
 if(view!=='editor')return
 $('edBoard').innerHTML=miniBoard({get:s=>ed.at[s]},'',ed.flip)
 $('edHands').hidden=!ed.hand
 if(ed.hand)for(const b of $('pageBody').querySelectorAll('[data-hand]')){const [c,t]=b.dataset.hand,n=ed.hand[c][t];b.querySelector('b').textContent=n;b.classList.toggle('none',!n)}
 for(const c of $('pageBody').querySelectorAll('[data-castle]')){const k=c.dataset.castle;c.disabled=!mayCastle(k);c.checked=!c.disabled&&ed.castle.includes(k)}
 for(const b of $('pageBody').querySelectorAll('[data-tool]'))b.setAttribute('aria-pressed',(ed.tool||'')===b.dataset.tool)
 const pass=edPassing();if(!pass.includes(ed.ep))ed.ep='-'
 $('edEpBox').hidden=!pass.length;$('edEp').innerHTML=['-',...pass].map(s=>'<option value="'+s+'"'+(s===ed.ep?' selected':'')+'>'+(s==='-'?'Nenhuma casa':s)+'</option>').join('')
 $('edTip').textContent=!ed.tool?'Arraste as peças. Fora do tabuleiro, elas saem.':ed.tool==='x'?'Clique nas peças que devem sair.':'Clique nas casas para colocar. O botão direito apaga.'
 $('edBoard').style.cursor=ed.tool?'pointer':'';$('edFen').value=edFen()
 const why=edWrong();$('edWhy').textContent=why;$('edGo').disabled=$('edPlay').disabled=!!why
}
function carry(e,p,from=''){
 if(e.button)return
 e.preventDefault();ed.dragged=false
 const size=$('edBoard').offsetWidth/8,ghost=document.createElement('div'),[x,y]=[e.clientX,e.clientY]
 ghost.className='edGhost';ghost.innerHTML=piece(p.type,p.color);ghost.style.width=ghost.style.height=size+'px'
 const place=v=>{ghost.style.transform='translate('+(v.clientX-size/2)+'px,'+(v.clientY-size/2)+'px)'}
 const moved=v=>{
  if(!ghost.isConnected){if(Math.hypot(v.clientX-x,v.clientY-y)<5)return;document.body.append(ghost);if(from){delete ed.at[from];drawEditor()}}
  place(v)
 }
 const end=v=>{
  for(const [n,f] of [['pointermove',moved],['pointerup',end],['pointercancel',end]])document.removeEventListener(n,f)
  if(!ghost.isConnected)return
  ghost.remove()
  if(!ed||view!=='editor')return
  const s=v.type==='pointerup'?edSquare(v):from
  // O clique que vem depois de arrastar da caixa não deve escolher a peça.
  if(!from){ed.dragged=true;setTimeout(()=>{if(ed)ed.dragged=false})}
  put1(s||'z0',s?p:null)
 }
 for(const [n,f] of [['pointermove',moved],['pointerup',end],['pointercancel',end]])document.addEventListener(n,f)
}
// O tabuleiro como está na tela: cores, peças, último lance e setas.
function boardSvg(files){
 const editing=view==='editor'&&ed
 const [,a,b]=palette(cfg),recent=editing?'':path[at].m,k=cfg.pieceSize,pad=(100-k)/2
 const text=(x,y,t,dark,end)=>!cfg.coords?'':'<text x="'+x+'" y="'+y+'" font-family="sans-serif" font-size="17" font-weight="600" opacity=".75" fill="'+(lightLevel(dark?b:a)>.18?'#101722':'#fff')+'"'+(end?' text-anchor="end"':'')+'>'+t+'</text>'
 let cells='',men=''
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){
  const s=editing&&ed.flip!==flip?sq(7-x,7-y):sq(x,y),p=editing?ed.at[s]:g.get(s),dark=(x+y)%2,box='x="'+x*100+'" y="'+y*100+'" width="100" height="100"'
  cells+='<rect '+box+' fill="'+(dark?b:a)+'"/>'+(recent.includes(s)?'<rect '+box+' fill="#f5cf4a" opacity=".4"/>':'')+(x?'':text(5,y*100+20,s[1],dark))+(y<7?'':text(x*100+94,793,s[0],dark,true))
  if(p)men+=pieceIn(p.type,p.color,x*100+pad,y*100+pad,k,files)
 }
 // No crazyhouse os bolsos entram acima e abaixo do tabuleiro: sem eles a posição não se entende.
 const hands=editing?ed.hand:isCasa(base)&&{w:g.pocket('w'),b:g.pocket('b')},turned=editing?ed.flip:flip
 let pockets=''
 if(hands)for(const [c,y] of [['w',turned?-92:808],['b',turned?808:-92]]){
  let x=8
  for(const t of 'pnbrq')if(hands[c][t]){pockets+=pieceIn(t,c,x,y,84,files)+(hands[c][t]>1?'<text x="'+(x+84)+'" y="'+(y+74)+'" font-family="sans-serif" font-size="30" font-weight="700" fill="#222">'+hands[c][t]+'</text>':'');x+=120}
 }
 if(hands)pockets='<rect y="-100" width="800" height="100" fill="#b9b6ad"/><rect y="800" width="800" height="100" fill="#b9b6ad"/>'+pockets
 return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 '+(hands?'-100 800 1000" width="1200" height="1500">':'0 800 800" width="1200" height="1200">')+(document.querySelector('defs')?.outerHTML||'') +cells+men+pockets+(editing?'':$('arrows').innerHTML.replace(/href="(arte[^"]+)"/g,(all,f)=>files?.[f]?'href="'+files[f]+'"':all))+'</svg>'
}
async function boardImage(){
 const img=new Image(),files=await photoData()
 img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(boardSvg(files))
 await img.decode()
 const c=document.createElement('canvas');c.width=1200;c.height=(view==='editor'&&ed?ed.hand:isCasa(base))?1500:1200
 c.getContext('2d').drawImage(img,0,0,c.width,c.height)
 return new Promise((ok,no)=>c.toBlob(b=>b?ok(b):no(Error('Não foi possível criar a imagem.')),'image/png'))
}
async function copyBoard(){
 let blob
 try{blob=await boardImage()}catch{return say('Não foi possível criar a imagem.')}
 try{await navigator.clipboard.write([new ClipboardItem({'image/png':blob})]);say('Imagem do tabuleiro copiada.')}
 catch{saveFile('tabuleiro.png',blob,'image/png');say('Imagem baixada: tabuleiro.png')}
}
async function copyFen(){
 const editing=view==='editor'&&ed,fen=editing?edFen():g.fen()
 try{await navigator.clipboard.writeText(fen);say('Posição copiada.')}catch{
  if(editing){if(view==='editor'&&ed===editing){$('edFen').select();say('Use Ctrl+C para copiar a posição.')}return}
  $('export').click()
 }
}
