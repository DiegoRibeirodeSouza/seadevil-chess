// Tabuleiro ao lado: um segundo tabuleiro para experimentar lances sem mexer na partida.
// Não consulta motor nenhum. Vale na correspondência e contra o computador; numa partida ao vivo contra outra pessoa, não abre.
const canSketch=()=>liveOn()?!!live.mail:mode==='play'&&!puzzle&&!drill&&!deck&&!quiz&&!ending&&!duel
const sketchKey=()=>liveOn()?'c:'+live.id:'p:'+currentId
let sketch=null,sketchPick='',sketchTurned=false,sketchDrag=null
const sketchSaved=()=>get('sketch',{})
function sketchKeep(){
 const all=sketchSaved();delete all[sketch.key]
 if(sketch.lines.length)all[sketch.key]={ply:sketch.ply,lines:sketch.lines,cur:sketch.cur,n:sketch.n,root:sketch.root}
 put('sketch',Object.fromEntries(Object.entries(all).slice(-20)))
}
// Acompanha a partida: a linha que previu o lance continua dali; a que não previu sai.
function sketchSync(){
 const key=sketchKey(),ply=path.length-1,root=base+'|'+path.slice(1,3).map(n=>n.m)
 if(sketch?.key!==key){const old=sketchSaved()[key];sketch={key,ply,lines:[],cur:0,n:0,root,...(old&&old.root===(base+'|'+path.slice(1,1+Math.min(2,old.ply)).map(n=>n.m))?old:{})};sketchPick=''}
 sketch.root=root
 if(sketch.ply===ply)return
 const played=path.slice(sketch.ply+1).map(n=>n.m),mine=sketch.lines[sketch.cur],fits=l=>played.length&&played.every((m,i)=>l[i]===m)
 const follows=mine&&fits(mine),kept=sketch.ply<ply?sketch.lines.filter(l=>fits(l)&&l.length>played.length):[]
 sketch.cur=Math.max(0,kept.indexOf(mine));sketch.n=follows&&kept.includes(mine)?Math.max(0,sketch.n-played.length):0
 sketch.lines=kept.map(l=>l.slice(played.length));sketch.ply=ply;sketchPick=''
 sketchKeep()
}
function sketchBoard(n=sketch.n){
 const b=new Chess(boardAt(path.length-1).fen())
 for(const m of (sketch.lines[sketch.cur]||[]).slice(0,n))b.move(obj(m))
 return b
}
function sketchPlay(m){
 const line=sketch.lines[sketch.cur]||[],head=line.slice(0,sketch.n),u=coord(m)
 if(line[sketch.n]===u)sketch.n++
 else{
  const next=[...head,u],known=sketch.lines.findIndex(l=>next.every((x,i)=>l[i]===x))
  if(known>=0)sketch.cur=known
  else if(sketch.lines.length&&sketch.n===line.length)sketch.lines[sketch.cur]=next
  else{
   if(sketch.lines.length>=12)return say('São doze linhas guardadas. Apague uma para começar outra.')
   sketch.lines.push(next);sketch.cur=sketch.lines.length-1
  }
  sketch.n=next.length
 }
 sketchPick='';moveSound(m.san);sketchKeep();sketchDraw()
}
// O lance de uma casa para outra. Rei sobre a torre, ou torre sobre o rei, é o roque, como no tabuleiro da partida.
function sketchGo(from,to){
 const b=sketchBoard(),all=from[1]==='@'?b.moves({square:from,verbose:true}):b.moves({square:from,verbose:true}),hits=all.filter(m=>m.to===to)
 if(hits.length>1&&hits[0].promotion){
  $('sketchPromo').innerHTML='<span>Promover a</span>'+['q','n','r','b'].map(t=>'<button type="button" data-t="'+t+'" aria-label="'+promotionNames[t]+'" title="'+promotionNames[t]+'">'+piece(t,b.turn())+'</button>').join('')
  $('sketchPromo').hidden=false
  for(const x of $('sketchPromo').querySelectorAll('button'))x.onclick=()=>sketchPlay(hits.find(m=>m.promotion===x.dataset.t))
  return true
 }
 const m=hits[0]||castlingOn(b,from,to,b.turn(),k=>b.moves({square:k,verbose:true}))
 if(m)sketchPlay(m)
 return !!m
}
function sketchDraw(){
 if(pane!=='sketch')return
 if(!canSketch())return closePane()
 sketchSync()
 const b=sketchBoard(),line=sketch.lines[sketch.cur]||[],turned=flip!==sketchTurned,start=boardAt(path.length-1)
 const aims=sketchPick?b.moves({square:sketchPick,verbose:true}).map(m=>m.to):[]
 $('sketchPromo').hidden=true
 $('sketchGrid').innerHTML=miniBoard(b,sketch.n?line[sketch.n-1]:path.at(-1).m,turned)
 ;[...$('sketchGrid').children].forEach((el,i)=>{
  const k=turned?63-i:i,s='abcdefgh'[k%8]+(8-(k>>3)),p=b.get(s)
  el.dataset.s=s
  el.classList.toggle('selected',s===sketchPick);if(aims.includes(s))el.classList.add(p?'take':'dot')
  if(b.in_check()&&p?.type==='k'&&p.color===b.turn())el.classList.add('check')
 })
 const pocket=c=>b.pocket?'<div class="sketchPocket">'+[...'pnbrq'].filter(t=>b.pocket(c)[t]).map(t=>'<button type="button" data-drop="'+t.toUpperCase()+'@"'+(c!==b.turn()?' disabled':'')+' aria-pressed="'+(sketchPick===t.toUpperCase()+'@'&&c===b.turn())+'">'+piece(t,c)+b.pocket(c)[t]+'</button>').join('')+'</div>':''
 $('sketchTop').innerHTML=pocket(turned?'w':'b');$('sketchLow').innerHTML=pocket(turned?'b':'w')
 for(const x of $('sketch').querySelectorAll('[data-drop]'))x.onclick=()=>{sketchPick=sketchPick===x.dataset.drop?'':x.dataset.drop;sketchDraw()}
 $('sketchState').textContent=b.in_checkmate()?'Mate':b.in_stalemate()?'Empate por afogamento':sketch.n?cn(b.turn())+' jogam · '+sketch.n+(sketch.n===1?' lance adiante':' lances adiante'):'Posição da partida · '+cn(b.turn()).toLowerCase()+' jogam'
 $('sketchBack').disabled=$('sketchHome').disabled=!sketch.n;$('sketchNext').disabled=sketch.n>=line.length
 $('sketchLines').innerHTML=sketch.lines.map((l,i)=>{
  const c=new Chess(start.fen())
  return '<div class="'+(i===sketch.cur?'on':'')+'"><p>'+l.map((u,k)=>{const f=c.fen().split(' '),m=c.move(obj(u));return (f[1]==='w'?f[5]+'. ':k?'':f[5]+'… ')+'<button type="button" data-l="'+i+'" data-n="'+(k+1)+'"'+(i===sketch.cur&&k+1===sketch.n?' aria-current="true"':'')+'>'+local(m.san)+'</button>'}).join(' ')+'</p><button type="button" class="icon" data-cut="'+i+'" title="Apagar esta linha" aria-label="Apagar esta linha">'+icon('Trash2')+'</button></div>'
 }).join('')||'<p class="sketchNone">Mova as peças aqui para experimentar. A partida não muda, nada é enviado ao adversário e nenhum motor é consultado.</p>'
}
$('sketchLines').onclick=e=>{
 const b=e.target.closest('button');if(!b)return
 if(b.dataset.cut!=null){const i=+b.dataset.cut;sketch.lines.splice(i,1);if(i===sketch.cur){sketch.cur=0;sketch.n=0}else if(i<sketch.cur)sketch.cur--}
 else{sketch.cur=+b.dataset.l;sketch.n=+b.dataset.n}
 sketchPick='';sketchKeep();sketchDraw()
}
const sketchStep=d=>{const n=Math.max(0,Math.min((sketch.lines[sketch.cur]||[]).length,sketch.n+d));if(n===sketch.n)return;sketch.n=n;sketchPick='';sketchKeep();sketchDraw()}
$('sketchBack').onclick=()=>sketchStep(-1);$('sketchNext').onclick=()=>sketchStep(1);$('sketchHome').onclick=()=>sketchStep(-99)
$('sketchFlip').onclick=()=>{sketchTurned=!sketchTurned;sketchDraw()}
$('sketchClose').onclick=closePane
const sketchSquare=e=>document.elementFromPoint(e.clientX,e.clientY)?.closest('#sketchGrid .sq')?.dataset.s||''
$('sketchGrid').onpointerdown=e=>{
 if(!e.isPrimary||e.button)return
 const s=sketchSquare(e);if(!s)return
 $('sketchGrid').focus({preventScroll:true})
 const b=sketchBoard()
 if(sketchPick&&sketchPick!==s&&sketchGo(sketchPick,s))return
 const own=b.get(s)?.color===b.turn(),was=sketchPick===s
 sketchPick=own?s:'';sketchDraw()
 if(own){sketchDrag={s,was,x:e.clientX,y:e.clientY,moved:false};$('sketchGrid').setPointerCapture(e.pointerId)}
}
$('sketchGrid').onpointermove=e=>{
 const d=sketchDrag;if(!d||!d.moved&&Math.hypot(e.clientX-d.x,e.clientY-d.y)<5)return
 const svg=$('sketchGrid').querySelector('[data-s="'+d.s+'"] svg'),ghost=$('ghost')
 if(!d.moved){d.moved=true;d.size=svg?.getBoundingClientRect().width||40;ghost.className='';ghost.innerHTML=svg?.outerHTML||'';if(svg)svg.style.opacity=.24}
 Object.assign(ghost.style,{display:'grid',left:e.clientX+'px',top:e.clientY+'px'});ghost.style.setProperty('zoom','1')
}
$('sketchGrid').onpointerup=e=>{
 const d=sketchDrag;sketchDrag=null;$('ghost').style.display='none';if(!d)return
 const s=sketchSquare(e)
 if(!d.moved){if(d.was){sketchPick='';sketchDraw()}return}
 if(!s||s===d.s||!sketchGo(d.s,s))sketchDraw()
}
$('sketchGrid').onpointercancel=()=>{sketchDrag=null;$('ghost').style.display='none';sketchDraw()}
// Com o tabuleiro ao lado em uso, as setas do teclado andam nele, e não na partida.
$('sketchGrid').onkeydown=e=>{
 const d={ArrowLeft:-1,ArrowRight:1,Home:-99,End:99}[e.key]
 if(!d&&e.key!=='Escape')return
 e.preventDefault();e.stopPropagation()
 if(d)sketchStep(d);else{sketchPick='';sketchDraw()}
}
function openSketch(){
 if(!canSketch())return say(liveOn()?'Numa partida ao vivo contra outra pessoa, experimentar lances num segundo tabuleiro é ajuda proibida.':'O tabuleiro ao lado serve para partidas em andamento. Aqui, jogue os lances no próprio tabuleiro.')
 showPane('sketch')
}
$('liveSketch').onclick=$('playSketch').onclick=openSketch
