let duel=null,pausedDuel=false,pausedSpec=null
// No crazyhouse só valem os motores da variante. Sem escolha, joga o que analisa.
function duelMotor(c){
 const id=duel?.spec.engines?.[c]||''
 return isCasa(base)?casaMotors().some(m=>m.id===id)?id:casaMotor()?.id||'':id
}
const duelName=c=>nameOf(duelMotor(c))
// Cada máquina avalia só na sua vez. A opinião de um lado é a da última posição em que ele calculou neste duelo.
const judges=new WeakMap()
const rivals=()=>!!duel&&native&&duelMotor('w')!==duelMotor('b')
function duelView(c){
 for(let i=at;i>=0;i--)if(judges.get(path[i])===c&&path[i].ev!=null)return path[i].ev
 return null
}
const barHeight=v=>v==null?50:50+48*Math.tanh(v/530)
function drawRivals(){
 const two=rivals()
 $('evalPair').hidden=!two;$('eval').hidden=two
 for(const c of 'wb'){
  const chip=$('view'+c);if(chip)chip.hidden=!two
  if(!two)continue
  const v=duelView(c),bar=$('bar'+c),col=bar.parentElement,name=duelName(c)
  col.style.flexDirection=flip?'column-reverse':'column';bar.style.height=barHeight(v)+'%';col.classList.toggle('blank',v==null)
  col.title='Barra da '+(c==='w'?'esquerda':'direita')+': avaliação de '+name+', que joga de '+cnl(c)
  if(chip){chip.lastChild.textContent=v==null?'—':scoreText(v);chip.title='O que '+name+' acha da posição (barra da '+(c==='w'?'esquerda':'direita')+'). Positivo favorece as brancas.'}
 }
}
function duelUI(){
 const c=matchClock,other=c&&c.owner!=='duel'&&!ended
 const training=trial&&trial.side!=='both'
 $('duelBar').hidden=!!live||!!puzzle||!(c||duel||pausedDuel)||!!training&&!c||!!series?.done
 $('duel').disabled=locked||!!ended||reviewing||!!drill||!!training||!!puzzle||!!ending||!!quiz
 $('duel').innerHTML=icon(duel?'Pause':'Swords')+(duel?'Pausar máquina':pausedDuel&&!ended?'Continuar máquina':'Máquina joga')
 $('duel').title='A máquina joga os dois lados a partir desta posição'
 $('duel').classList.toggle('on',!!duel)
 $('pace').hidden=!!other||!!training
 $('pace').disabled=!!ended||reviewing
 $('pace').innerHTML=icon('Clock3')+'Tempo · '+esc(timeLabel(duel?.spec||defaultDuel()))
 $('takeOver').hidden=!pausedDuel||!!ended
 $('takeOver').innerHTML=icon('Gamepad2')+'Assumir as '+cnl(g.turn())
 $('pauseClock').hidden=!other
 $('pauseClock').innerHTML=icon(c?.paused?'Play':'Pause')+(c?.paused?'Retomar relógio':'Pausar relógio')
}
function haltDuel(paused=true){
 if(!duel)return
 const session=duel
 duel=null;pausedDuel=paused;pausedSpec=session.spec
 clearTimeout(session.timer)
 session.cancel?.()
 if(session.spec.ponder&&native&&dados)ask('refletir-parar').catch(()=>{})
 if(paused&&matchClock)pauseClock()
}
function pauseDuel(reason){
 if(!duel)return
 haltDuel()
 render();think()
 if(reason)say(reason)
}
function startDuel(spec=defaultDuel(),resume=false){
 if(ended||puzzle||reviewing||duel)return
 if(casaMissing())return needCasa()
 stopAuto();cancelReview();running?.();running=null
 mode='analysis';power=true;pausedDuel=false
 selected='';legal=[];rows=[]
 if(resume&&matchClock){
  spec=matchClock.spec
  matchClock.owner='duel';matchClock.paused=false
 }else{
  attachClocks(spec,'duel')
  recordTimeControl(spec)
 }
 duel={spec,stockfish:native}
 // Partida nova entre motores leva o nome dos dois.
 if(native&&(series||path.length===1))Object.assign(path[0].headers??={},{White:duelName('w'),Black:duelName('b')})
 remember();render();think()
}
// O que as setas mostram no duelo: 0 o lance que o motor pretende, 1 a linha de raciocínio dele, 2 as alternativas que ele compara.
// Só as alternativas custam força: o motor divide o tempo entre elas. Medido em 28/12/2026 com o Stockfish 17.1, 60 partidas por caso, ele contra ele mesmo:
// com 3 linhas fez 17 pontos em 60, e com 5 linhas, 16,5.
function duelKind(){return cfg.duelKind??(cfg.sequence?1:0)}
function duelN(){return duelKind()?Math.max(2,Math.min(5,cfg.duelN||3)):1}
function openDuelArrows(){
 const running=!!duel
 modal('Setas no duelo',options('dKind','O que mostrar',['Nada','Só o lance','Raciocínio','Alternativas'],cfg.duelArrows===false?0:duelKind()+1)+'<div id="dCount">'+options('dN','Quantas setas',['2','3','4','5'],Math.max(2,Math.min(5,cfg.duelN||3))-2)+'</div><p id="dText" role="status"></p><p id="dWarn" class="warn" role="alert" hidden></p><button class="primary" id="dSave">Usar</button>')
 const show=()=>{
  const k=+$('dKind').value-1
  $('dCount').hidden=k<1
  $('dText').textContent=['O tabuleiro fica sem setas.','Uma seta: o lance que o motor pretende fazer. Não custa nada ao motor.','Setas numeradas: o lance e as respostas que o motor espera, em ordem. Não custa nada ao motor.','Uma seta para cada lance que o motor está comparando naquele momento.'][k+1]
  $('dWarn').hidden=k!==2
  $('dWarn').textContent=k===2?'Atenção: isto enfraquece os dois motores. Para comparar vários lances, eles pensam menos fundo em cada um. Nos nossos testes, o Stockfish com 3 alternativas fez 17 pontos em 60 contra ele mesmo sem elas, cerca de 160 pontos de rating a menos. Para saber qual motor é melhor, use Raciocínio.':''
 }
 $('dKind').onchange=show;show()
 // A janela pausa o duelo. Fechada, ele segue de onde estava.
 if(running)$('modal').addEventListener('close',()=>{if(pausedDuel&&!duel)$('duel').click()},{once:true})
 $('dSave').onclick=()=>{
  const k=+$('dKind').value-1
  cfg.duelArrows=k>=0;if(k>=0)cfg.duelKind=k
  cfg.duelN=+$('dN').value+2;put('cfg',cfg);closeModal();arrowsUI();arrows()
 }
}
function duelTurn(){
 const job=duel
 if(!job)return
 const settled=settle()
 if(settled){path[at].timeResult=settled;path[at].agreed=true;ended=settled==='1/2-1/2'?'Empate combinado pelos dois motores':cn(settled==='1-0'?'w':'b')+' vencem · vantagem decisiva'}
 if(ended){haltDuel(false);render();say(ended);seriesOver();return}
 const fen=g.fen(),ply=at
 const current=()=>duel===job&&ply===at&&fen===g.fen()
 const ms=matchClock?clockBudget():job.spec.ms
 const wide=wantArrows()&&duelKind()===2?duelN():1
 job.cancel=request(fen,ms,wide,data=>{
  if(!current())return
  if(job.stockfish&&!native)return pauseDuel('O motor parou de responder. A continuação foi pausada.')
  if(!data.lines?.length){if(data.done)pauseDuel((native?duelName(fen.split(' ')[1]):'O motor')+' não respondeu. Posição preservada.');return}
  if(data.done&&!freezeClock())return
  const choice=data.best||data.lines[0].pv[0]
  if(!choice||!new Chess(fen).move(obj(choice)))return pauseDuel('O motor retornou um lance inválido.')
  // A resposta final traz só o lance escolhido. As outras setas continuam as do último cálculo.
  rows=data.done&&wide>1?[data.lines[0],...rows.filter(l=>l.pv[0]!==data.lines[0].pv[0])].slice(0,wide):data.lines
  if(data.lines[0].score!=null)judges.set(path[at],fen.split(' ')[1]),path[at].by=rivals()?duelMotor(g.turn())||'padrão':undefined,path[at].ev=data.lines[0].score*(g.turn()==='w'?1:-1)
  lines(data.depth,data.done);arrows();meter();graph()
  if(!data.done)return
  job.timer=setTimeout(()=>{
   if(!current())return
   job.cancel=null
   move(obj(choice),true)
  },job.spec.delay)
 },3,ply,true)
}
$('pace').onclick=configureDuel
$('duel').onclick=()=>duel?pauseDuel():pausedDuel?startDuel(matchClock?.spec||pausedSpec||defaultDuel(),true):configureDuel()
$('pauseClock').onclick=()=>{
 if(!matchClock)return
 if(matchClock.paused)resumeClock()
 else{pauseClock();render();think()}
}
$('takeOver').onclick=()=>{
 if(!pausedDuel||ended)return
 trialFork();if(trial)trial.side=g.turn()
 series=null;pausedDuel=false;path.length=at+1;mode='play';playFloor=at;human=g.turn();flip=human==='b';power=false
 if(matchClock){matchClock.owner='human';matchClock.paused=false}
 go(at)
}
