// Comandos da partida contra a máquina: voltar lance, dica, propor empate e desistir.
let playFloor=0,hinted=null,playSaid={node:null,text:''},drawWait={root:null,ply:0}
const facing=()=>mode==='play'&&!live&&!trial&&!ending&&!quiz&&!puzzle&&!drill&&!deck
const myMove=()=>facing()&&!ended&&at===path.length-1&&g.turn()===human&&!matchClock?.paused&&!held()
// Como a partida acabou, quando não foi no tabuleiro nem no relógio. Só vale enquanto ela está aberta como partida.
function closing(n){
 if(mode!=='play'||!n.timeResult)return ''
 return n.agreed==='resign'?cn(n.timeResult==='1-0'?'w':'b')+' vencem · desistência':n.agreed==='draw'?'Empate de comum acordo':''
}
// Quantos lances sair para voltar a ser a vez da pessoa. A partida nunca encolhe além de onde ela assumiu.
function backTo(){
 if(!facing()||ended||at!==path.length-1||matchClock?.paused)return -1
 const to=at-(g.turn()===human?2:1)
 return to>=playFloor?to:-1
}
function playUI(){
 const on=facing()&&!ended
 $('playBar').hidden=!on
 if(!on)return
 const mine=myMove(),text=playSaid.node===path[at]?playSaid.text:''
 $('playText').textContent=text;$('playText').hidden=!text
 $('playBack').disabled=backTo()<0
 $('playHint').disabled=!mine
 $('playDraw').disabled=!mine||at<2||drawWait.root===path[0]&&at<drawWait.ply
 $('playResign').disabled=path.length<2
}
function playTell(text){playSaid={node:path[at],text};playUI()}
function finishGame(score,how){
 if(!facing()||ended)return
 if(at!==path.length-1)go(path.length-1)
 if(ended)return
 running?.();running=null;closePromotion();dropPre(false);dropTry(false)
 const n=path[at]
 n.timeResult=score;n.agreed=how;ended=closing(n)
 if(matchClock){
  const c=matchClock
  c.left=readBalances();c.since=null;c.paused=true;c.flag=ended;clearInterval(clockTimer)
 }
 selected='';drag=null;legal=[];rows=[]
 remember();render();restEngines();say(ended);sound('end')
}
$('playBack').onclick=()=>{
 const to=backTo();if(to<0)return
 running?.();running=null;dropPre(false)
 const from=path[to],gone=path[to+1]
 // Só some do estudo o que foi jogado agora. O que tem variante, anotação ou continuação fica guardado.
 let n=gone,plain=true
 while(n){plain&&=n.kids.length<2&&!n.note&&!n.nags?.length&&!Object.keys(n.drawings||{}).length;if(n===path[at]){plain&&=!n.kids.length;break}n=n.kids[0]}
 if(plain&&n)from.kids=from.kids.filter(k=>k!==gone)
 if(matchClock){const c=matchClock;c.left=readBalances();c.since=null;c.node=from}
 path.length=to+1;go(to)
}
$('playHint').onclick=()=>{
 if(!myMove())return
 const here=path[at]
 const show=()=>{
  const u=hinted.u,drop=u[1]==='@'
  if(!hinted.full&&!drop){hinted.full=true;playTell('Olhe para esta peça. Aperte Dica de novo para ver o lance.');$('arrows').innerHTML=arrow(u.slice(0,2),u.slice(0,2),colors[0],0);return}
  playTell('Um bom lance é '+local(new Chess(g.fen()).move(obj(u)).san)+'.')
  $('arrows').innerHTML=arrow(u.slice(0,2),u.slice(2,4),colors[0],0,g.turn())
 }
 if(hinted?.node===here)return show()
 playTell('Procurando um bom lance…');running?.()
 running=request(g.fen(),700,1,data=>{
  if(path[at]!==here||!data.done)return
  running=null
  const u=data.lines?.[0]?.pv?.[0]
  if(!u)return playTell('O motor não respondeu.')
  hinted={node:here,u,full:false};show()
 })
}
// A máquina aceita quando está pior ou quando, depois do lance 20, ninguém tem vantagem.
$('playDraw').onclick=()=>{
 if(!myMove())return
 const here=path[at]
 playTell('A máquina está pensando na proposta…');$('playDraw').disabled=true;running?.()
 running=request(g.fen(),700,1,data=>{
  if(path[at]!==here||!data.done)return
  running=null
  const score=data.lines?.[0]?.score
  if(score==null)return playTell('O motor não respondeu.')
  if(-score<=-120||at>=40&&-score<=30)return finishGame('1/2-1/2','draw')
  drawWait={root:path[0],ply:at+10}
  playTell('A máquina recusou o empate.'+(at<40&&Math.abs(score)<=30?' Ela só aceita posição igual depois do lance 20.':' Ela quer continuar.'))
 })
}
let resignTimer=null
function resetResign(){clearTimeout(resignTimer);resignTimer=null;$('playResign').textContent='Desistir';$('playResign').classList.remove('bad')}
$('playResign').onclick=()=>{
 if(resignTimer){resetResign();return finishGame(human==='w'?'0-1':'1-0','resign')}
 $('playResign').textContent='Confirmar?';$('playResign').classList.add('bad')
 resignTimer=setTimeout(resetResign,4000)
}
// A partida contra a máquina vai para uma base própria, onde aparece em Partidas e serve ao treino dos erros.
function keepGame(){
 const root=path[0]
 if(!dados||root.kept||!facing()||playFloor||!blank()||path.length<13)return
 root.kept=true;remember()
 const was=root.headers,now=new Date(),foe=isCasa(base)||isMaia(rival)?foeName():foeName()+' · '+(strength(level)>=TOP?'força máxima':strength(level)),me=human==='w'
 root.headers={Event:'Partida contra a máquina',Site:'Seadevil Chess',Date:now.getFullYear()+'.'+String(now.getMonth()+1).padStart(2,'0')+'.'+String(now.getDate()).padStart(2,'0'),White:me?'Você':foe,Black:me?foe:'Você',...(was?.TimeControl?{TimeControl:was.TimeControl}:{})}
 let text
 try{text=pgn()}finally{if(was)root.headers=was;else delete root.headers}
 ask('guardar-minha',{pgn:text}).then(d=>d.novas&&loadBases()).then(()=>{explored.clear();drawSources()}).catch(e=>say(e.message))
}
