// Lance antecipado: marcado enquanto o adversário pensa e jogado na hora em que ele responde, se ainda for possível.
// Segue o costume do Lichess: um lance por vez, a peça alcança as casas como se o tabuleiro estivesse livre
// (a peça que está no caminho pode ser capturada ou sair), e qualquer clique no tabuleiro cancela.
const canPre=()=>cfg.pre!==false&&computer()&&!puzzle&&!drill&&!quiz&&!duel&&!matchClock?.paused
// Quem está com a mão no tabuleiro: no lance antecipado, é a pessoa, e não quem tem a vez.
const mover=()=>canPre()?human:g.turn()
function preMoves(s){
 const c=human,up=c==='w'?1:-1,out=[],all=[1,2,3,4,5,6,7,8].flatMap(r=>[...'abcdefgh'].map(f=>f+r)),own=t=>g.get(t)?.color===c
 if(s[1]==='@')return all.filter(t=>!own(t)&&(s!=='P@'||t[1]>1&&t[1]<8)).map(to=>({from:s,to}))
 const p=g.get(s);if(p?.color!==c)return out
 for(const t of all){
  const x=t.charCodeAt(0)-s.charCodeAt(0),y=t[1]-s[1],a=Math.abs(x),b=Math.abs(y)
  if(!a&&!b)continue
  const line=!a||!b,cross=a===b,rook=f=>{const r=g.get(f+s[1]);return r?.type==='r'&&r.color===c}
  const home=s===(c==='w'?'e1':'e8')&&!b
  const ok={p:a<2&&y===up||!a&&y===2*up&&+s[1]===(c==='w'?2:7),n:a*b===2,b:cross,r:line,q:line||cross,k:a<2&&b<2||home&&(x===2&&rook('h')||x===-2&&rook('a'))}[p.type]
  if(ok)out.push({from:s,to:t,...(p.type==='p'&&+t[1]===(c==='w'?8:1)?{promotion:'q'}:{})})
 }
 return out
}
function setPre(m){pre={...m,node:path[at]};selected='';legal=[];draw()}
function dropPre(redraw=true){
 if(!pre)return false
 pre=null;if(redraw)draw()
 return true
}
// Chamada a cada mudança de posição. O lance só vale para a resposta àquela posição.
function followPre(){
 if(!pre||!ended&&path[at]===pre.node)return
 const m=pre;pre=null
 if(path[at-1]!==m.node||ended||mode!=='play'||g.turn()!==human)return
 const here=path[at]
 // Depois que a resposta do adversário terminar de entrar na partida.
 Promise.resolve().then(()=>{
  if(path[at]!==here||ended||mode!=='play'||g.turn()!==human||matchClock?.paused)return
  const fit=g.moves({verbose:true}).find(x=>x.from===m.from&&x.to===m.to&&(!x.promotion||x.promotion===(m.promotion||'q')))
  if(fit)move({from:m.from,to:m.to,...(fit.promotion?{promotion:fit.promotion}:{})})
 })
}
// A peça ou a casa já escolhida continua na mão quando o adversário responde no meio do gesto.
function keepHand(hand,held){
 if(!hand||ended||mode!=='play'||g.turn()!==human||matchClock?.paused)return
 if(hand[1]==='@'?!g.pocket||!g.pocket(human)[hand[0].toLowerCase()]:g.get(hand)?.color!==human)return $('ghost').style.display='none'
 selected=hand;legal=g.moves({square:hand,verbose:true});drag=held
}
function preMarks(){
 if(!pre)return
 for(const s of [pre.from,pre.to])$('grid').querySelector('[data-s="'+s+'"]')?.classList.add('ahead')
 const t=pre.from[1]==='@'?pre.from[0].toLowerCase():pre.promotion
 if(!t)return
 if(in3d()){manOn(pre.to)?.parentNode.classList.add('faded');$('men').innerHTML+=man(pre.to,t,human,'aheadPiece');return}
 const cell=$('grid').querySelector('[data-s="'+pre.to+'"]')
 if(cell)cell.innerHTML+='<div class="aheadPiece">'+piece(t,human)+'</div>'
}

// --- Promoção ---
// As quatro peças aparecem na coluna do peão, a dama na casa onde ele chega. cfg.promo: 0 pergunta sempre, 1 dama no lance antecipado, 2 sempre dama.
let promoting=null
const promotionNames={q:'Dama',n:'Cavalo',r:'Torre',b:'Bispo'}
function askPromotion(m,ahead,ctrl=false){
 const done=p=>{const o={from:m.from,to:m.to,promotion:p};ahead&&canPre()?setPre(o):move(o)}
 if(!ctrl&&(cfg.promo===2||cfg.promo===1&&ahead))return done('q')
 const [x,y]=xy(m.to),c=ahead?human:g.turn(),box=$('promote')
 promoting={node:path[at],ahead}
 const place=row=>{const q=project(x+.5,row+.5);return in3d()?'left:'+pct(q.x-.0625)+';top:'+pct(q.y-.0625):'left:'+x*12.5+'%;top:'+row*12.5+'%'}
 box.innerHTML=Object.entries(promotionNames).map(([p,name],i)=>'<button type="button" id="prom'+p+'" title="'+name+'" aria-label="'+name+'" style="'+place(y?7-i:i)+'">'+piece(p,c)+'</button>').join('')
 box.hidden=false
 for(const p of 'qnrb')$('prom'+p).onclick=()=>{closePromotion();done(p)}
 $('promq').focus?.({preventScroll:true})
}
function closePromotion(){
 if(!promoting)return false
 promoting=null;$('promote').hidden=true;$('promote').innerHTML=''
 return true
}
$('promote').onpointerdown=e=>{e.stopPropagation();if(e.target===$('promote')){closePromotion();select('')}}
$('promote').oncontextmenu=e=>e.preventDefault()
// Se o adversário responde com a escolha aberta, ela continua valendo para o lance de verdade.
const followPromotion=()=>{if(promoting&&path[at]!==promoting.node&&!(promoting.ahead&&path[at-1]===promoting.node&&mode==='play'&&!ended))closePromotion()}
