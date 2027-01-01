// Roda do mouse sobre o tabuleiro. cfg.wheel: 0 percorre os lances da partida, 1 a melhor linha da máquina, 2 não faz nada. Shift troca os dois primeiros.
// A linha da máquina é só mostrada: usa o mesmo desenho do lance tentado nos treinos, e a partida, o PGN e as variantes não mudam.
const wheelNames=['Lances da partida','Lances da máquina','Desligada']
const wheelBusy=()=>!!view||$('modal').open||!!puzzle||!!drill||!!quiz||!!deck||!!ending||!!duel||reviewing||!!drag||!!pre||!!promoting||!!matchClock&&!ended
const shownBoard=()=>tried?.walk?tried.b:g
let wheelSum=0,wheelAt=0,wheelWait=false
function wheelStep(way,machine){
 if(tried&&!tried.walk)return
 // Contra uma pessoa ou contra o computador, a roda nunca mostra lance de motor.
 if(!tried?.walk&&(!machine||locked||mode==='play'))return nav(at+way)
 const w=tried?.walk
 if(way<0&&!w)return nav(at-1)
 if(w)return walkTo(w,w.n+way)
 if(ended)return
 const line=(rows[0]||seen.get(path[at])?.lines[0])?.pv
 if(!line?.length)return wheelTell(power?'A máquina ainda está começando a analisar esta posição.':'Ligue a análise para percorrer os lances da máquina.')
 stopAuto()
 const b=new Chess(g.fen()),moves=[]
 for(const u of line){const m=b.move(obj(u));if(!m)break;moves.push(m)}
 // A linha fica como está, mesmo que o motor mude de ideia enquanto a pessoa olha.
 if(moves.length)walkTo({fen:g.fen(),moves,n:0},1)
}
function walkTo(w,n){
 if(n>w.moves.length)return wheelTell('Fim da linha calculada pela máquina.')
 if(n<1){dropTry();wheelWait=true;return}
 const b=new Chess(w.fen),made=w.moves[n-1]
 for(const m of w.moves.slice(0,n))b.move(obj(coord(m)))
 threat=null
 tried={b,m:coord(made),bad:false,walk:{...w,n}}
 selected='';legal=[];moveSound(made.san);draw();strips()
}
const walkText=w=>'Linha da máquina · '+local(w.moves[w.n-1].san)+' · '+w.n+' de '+w.moves.length
let wheelSaid=0
function wheelTell(text){if(performance.now()-wheelSaid>2500){wheelSaid=performance.now();say(text)}}
$('board').onwheel=e=>{
 const kind=cfg.wheel||0,d=(e.deltaY||e.deltaX)*(e.deltaMode===1?33:e.deltaMode===2?300:1)
 // Com Ctrl é o zoom do navegador. Em janela estreita, a roda precisa rolar a página.
 if(kind===2||!d||e.ctrlKey||e.metaKey||document.documentElement.scrollHeight>innerHeight+2)return
 e.preventDefault()
 const now=performance.now(),idle=now-wheelAt;wheelAt=now
 if(idle>250||wheelSum*d<0){wheelSum=0;if(idle>250)wheelWait=false}
 if(wheelBusy())return
 // Um clique da roda é um passo. No touchpad, que manda muitos toques pequenos, é preciso juntar.
 wheelSum+=d
 if(Math.abs(wheelSum)<50)return
 wheelSum=0
 // Voltar toda a linha da máquina para na posição de onde ela saiu. Só um novo giro recua na partida.
 if(d<0&&wheelWait)return
 wheelStep(d>0?1:-1,(kind===1)!==e.shiftKey)
}
// Barra de espaço: um lance da linha da máquina por aperto, seja qual for a escolha da roda. Com Shift, volta um.
// Depois de um clique, o botão clicado continua com o foco. A barra só o aciona se a pessoa chegou a ele pela tecla Tab.
let tabbed=false,spaceTaken=false
// Campo de texto ou régua: as letras, as setas, Home e End são dele. Caixas de marcar só usam a barra de espaço.
const writing=e=>{const t=e.target;return /^(TEXTAREA|SELECT)$/.test(t?.tagName)||!!t?.isContentEditable||t?.tagName==='INPUT'&&!/^(checkbox|radio|button)$/.test(t.type)}
const typing=e=>/^(INPUT|TEXTAREA|SELECT|SUMMARY)$/.test(e.target?.tagName)||!!e.target?.isContentEditable
document.addEventListener('pointerdown',()=>{tabbed=false},true)
document.addEventListener('keydown',e=>{
 if(e.key==='Tab')tabbed=true
 if(e.key!==' '||e.ctrlKey||e.altKey||e.metaKey||typing(e)||view||$('modal').open||!$('menu').hidden||tabbed&&e.target?.tagName==='BUTTON')return
 e.preventDefault();spaceTaken=true
 if(e.repeat||wheelBusy())return
 if(locked||mode==='play'&&!ended)return wheelTell('Durante a partida, a máquina não mostra lances.')
 if(e.shiftKey){if(tried?.walk)walkTo(tried.walk,tried.walk.n-1);return}
 wheelStep(1,true)
})
// O Firefox aciona o botão ao soltar a tecla.
document.addEventListener('keyup',e=>{if(e.key===' '&&spaceTaken){spaceTaken=false;e.preventDefault()}})

// A roda sobre um tabuleiro pequeno passa os lances dele. Quem vinha rolando a página continua rolando, mesmo que o ponteiro caia num tabuleiro.
let pageRolled=0
document.addEventListener('wheel',e=>{if(!e.target.closest?.('#mini,[data-q],#openBoard'))pageRolled=performance.now()},{passive:true,capture:true})
function rollOver(el,step){
 let sum=0,last=0
 el.onwheel=e=>{
  const d=(e.deltaY||e.deltaX)*(e.deltaMode===1?33:e.deltaMode===2?300:1),now=performance.now()
  if(!d||e.ctrlKey||e.metaKey)return
  if(now-pageRolled<300){pageRolled=now;return}
  e.preventDefault();e.stopPropagation()
  if(now-last>250||sum*d<0)sum=0
  last=now;sum+=d
  if(Math.abs(sum)<50)return
  sum=0;step(d>0?1:-1)
 }
}
