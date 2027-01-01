// Crazyhouse na tela: bolsos ao lado do tabuleiro, peça solta em seta e escolha do motor da variante.
const pieceNames={p:'peão',n:'cavalo',b:'bispo',r:'torre',q:'dama'}
let motorsKnown=false
const casaMotors=()=>motorList.filter(m=>m.variante==='crazyhouse')
const casaMotor=()=>{const l=casaMotors();return l.find(m=>m.id===cfg.casa)||l.find(m=>m.id==='fairy-casa')||l[0]}
// Só o Fairy-Stockfish tem níveis. Contra a pessoa ele vem primeiro.
const casaRival=()=>casaMotors().find(m=>m.id===cfg.casaFoe)||casaMotors().find(m=>m.id==='fairy-casa')||casaMotor()
const casaMissing=()=>isCasa(base)&&(!native||!dados||motorsKnown&&!casaMotor())
// O motor que analisa o que está no tabuleiro agora.
const analyst=()=>isCasa(base)?casaMotor()?.id||'':cfg.engine||''
const analystName=()=>isCasa(base)?casaMotor()?.nome||'Crazyhouse':nameOf(cfg.engine)
const foeName=()=>isCasa(base)?casaRival()?.nome||'Computador':rival||native?nameOf(rival):'Seadevil'
const searchKey=()=>native+'|'+cfg.n+'|'+analyst()
function needCasa(){
 if(native&&dados)return openMotors()
 say('A análise de crazyhouse precisa do programa instalado.')
}
const pocketRow=(hand,c,tag='span')=>[...'pnbrq'].map(t=>{
 const n=hand[t],u=t.toUpperCase()+'@'
 return '<'+tag+(tag==='button'?' type="button" data-drop="'+u+'" aria-pressed="'+(selected===u&&c===mover())+'" aria-label="'+(n?n+' '+pieceNames[t]+' no bolso':'Nenhum '+pieceNames[t])+'"'+(n?'':' disabled'):n?'':' class="none"')+'>'+piece(t,c)+(n>1?'<b>'+n+'</b>':'')+'</'+tag+'>'
}).join('')
const pocketHTML=c=>'<span class="pocket" data-c="'+c+'" role="group" aria-label="Bolso das '+cnl(c)+'">'+pocketRow(shownBoard().pocket(c),c,'button')+'</span>'
// Bolsos parados, para as miniaturas de uma variante.
const pocketNote=(b,c)=>b.pocket?'<div class="pocket still">'+pocketRow(b.pocket(c),c)+'</div>':''
function markPockets(){for(const b of document.querySelectorAll('.strip [data-drop]')){const s=b.querySelector('svg');if(s&&!drag)s.style.opacity='';b.setAttribute('aria-pressed',selected===b.dataset.drop&&b.parentElement.dataset.c===mover())}}
// Do bolso, a peça sai como as outras: clique e clique, ou arrastando. Depois de apanhada, quem cuida é o tabuleiro.
function takeDrop(e,keyboard=false){
 const b=e.target.closest?.('[data-drop]')
 if(!b||b.disabled||matchClock?.paused||!keyboard&&(!e.isPrimary||e.button))return
 if(duel)return pauseDuel('Máquina pausada.')
 dropTry()
 dropPre()
 const ahead=canPre()
 if(ended||computer()&&!ahead)return
 if(mode==='play'&&!ahead&&g.turn()!==human)return say('Volte à sua vez ou abra Análise.')
 if(b.parentElement.dataset.c!==mover())return ahead?undefined:say('Agora jogam as '+cnl(g.turn())+'.')
 const s=b.dataset.drop,was=s===selected
 if(keyboard)return select(was?'':s)
 e.preventDefault();drag={s,x:e.clientX,y:e.clientY,was}
 board.setPointerCapture(e.pointerId);select(s)
}
for(const id of ['top','bottom']){
 $(id).onpointerdown=e=>takeDrop(e)
 $(id).onclick=e=>{if(!e.detail)takeDrop(e,true)}
}
// Seta de peça solta: não tem casa de origem, então a própria peça aparece na casa, com um anel da cor da linha.
function dropMark(type,s,col,i,c=g.turn()){
 const [x,y]=xy(s).map(v=>v*100+50),r=43-Math.min(i,4)*3
 return '<g opacity="'+(i===0?.96:.86)+'"><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+col+'" fill-opacity=".2" stroke="'+col+'" stroke-width="'+(i===0?8:6)+'"/>'+pieceIn(type.toLowerCase(),c,x-31,y-31,62)+'</g>'
}
function newCasa(){
 if(busyLive()||locked)return
 $('home').click()
 setup(casaStart)
 say('Crazyhouse: o que você captura vai para o bolso e volta com a sua cor.')
}
