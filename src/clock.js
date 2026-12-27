// All internal times are milliseconds. The timer repaints the display, it never
// subtracts time itself. A late event must still be checked at move submission.
let matchClock=null,clockTimer=null
function timeText(ms,tenth=false){
 const ticks=Math.ceil(Math.max(0,ms)/(tenth?100:1000)),s=tenth?Math.floor(ticks/10):ticks
 return String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0')+(tenth?'.'+ticks%10:'')
}
// Por correspondência, o prazo é em dias. Perto do fim, volta a ser um relógio.
function dayText(ms){
 const m=Math.floor(Math.max(0,ms)/60000),h=Math.floor(m/60),d=Math.floor(h/24)
 return d?d+' d'+(h%24?' '+h%24+' h':''):h?h+' h'+(m%60?' '+m%60+' min':''):timeText(ms)
}
function timeLabel(t){
 if(t.type==='none')return 'Sem relógio'
 if(t.type==='fixed')return (t.ms/1000).toLocaleString('pt-BR')+' s / lance'
 function part(c){return (t[c]%60000?timeText(t[c]):t[c]/60000)+'+'+t[c+'inc']/1000}
 return part('w')+(part('b')!==part('w')?' · '+part('b'):'')
}
function readBalances(now=performance.now()){
 const c=matchClock
 if(!c)return null
 const values={...c.left}
 if(c.since!=null)values[c.turn]=Math.max(0,values[c.turn]-(now-c.since))
 return values
}
function clockSnapshot(){
 if(!matchClock)return null
 const {spec,turn,owner,flag}=matchClock
 return {spec,turn,owner,flag,left:readBalances()}
}
function clearClocks(){
 clearInterval(clockTimer);clockTimer=null;matchClock=null
}
function attachClocks(spec,owner,restored=null){
 clearClocks()
 if(spec?.type!=='clock')return
 matchClock={spec,owner,turn:g.turn(),left:restored?.left||{w:spec.w,b:spec.b},node:path[at],since:null,paused:!!restored,flag:restored?.flag||''}
 if(matchClock.flag)ended=matchClock.flag
 if(restored&&owner==='duel'&&!ended)pausedDuel=true
}
function drawClocks(){
 if(live)return drawLiveClocks()
 const c=matchClock
 if(!c)return
 const balances=readBalances()
 for(const side of ['w','b']){
  const el=$('clock'+side)
  if(!el)continue
  el.textContent=timeText(balances[side],balances[side]<10000)
  el.classList.toggle('active',c.turn===side&&c.since!=null)
  el.classList.toggle('low',balances[side]<10000)
 }
}
function expireClock(){
 const c=matchClock
 if(!c||c.flag)return
 c.left[c.turn]=0;c.since=null;c.paused=true
 clearInterval(clockTimer)
 const winner=opp(c.turn)
 // House rule: time loss except against a bare king or a dead position.
 // No crazyhouse não há empate por falta de material: qualquer captura volta ao tabuleiro. O árbitro do torneio e o Lichess decidem igual.
 const bare=!isCasa(base)&&!g.board().flat().some(p=>p&&p.color===winner&&p.type!=='k')
 c.flag=bare||g.insufficient_material()?'Empate · tempo sem material':cn(winner)+' vencem por tempo'
 if($('modal').open)closeModal()
 ended=c.flag
 if(!c.node.kids.length)c.node.timeResult=bare||g.insufficient_material()?'1/2-1/2':winner==='w'?'1-0':'0-1'
 haltDuel(false);pausedDuel=false;running?.();running=null
 closePromotion();pre=null;selected='';drag=null;legal=[];rows=[];$('ghost').style.display='none'
 remember();render();restEngines();say(ended);seriesOver()
}
function clockTick(){
 const c=matchClock
 if(!c||c.since==null)return
 if(readBalances()[c.turn]<=0)expireClock()
 else drawClocks()
}
function startTick(){
 const c=matchClock
 if(!c||c.paused||c.flag||ended||c.since!=null)return
 c.turn=g.turn();c.since=performance.now()
 clearInterval(clockTimer)
 clockTimer=setInterval(clockTick,80)
 clockTick()
}
function freezeClock(){
 const c=matchClock
 if(!c)return true
 if(c.flag)return false
 c.left=readBalances();c.since=null;clearInterval(clockTimer)
 if(c.left[c.turn]<=0){expireClock();return false}
 drawClocks();return true
}
function pauseClock(){
 const c=matchClock
 if(!c||c.paused||ended)return
 if(!freezeClock())return
 c.paused=true;dropPre();closePromotion()
 running?.();running=null
 remember()
}
function resumeClock(){
 const c=matchClock
 if(!c||c.flag||ended)return
 if(c.owner==='duel'){startDuel(c.spec,true);return}
 c.paused=false;remember();render();think()
}
function clockAfterMove(side,next){
 const c=matchClock
 if(!c)return
 c.left[side]+=c.spec[side+'inc']
 c.node=next;c.turn=opp(side)
 next.remainingMs=Math.round(c.left[side])
 delete next.timeResult
}
function clockBudget(){
 const c=matchClock
 const left=readBalances()[c.turn],inc=c.spec[c.turn+'inc']
 return Math.max(60,Math.min(30000,Math.floor(left/32+inc*.7),Math.floor(left*.6)))
}
function uciBalances(){
 const c=matchClock
 if(!c||c.paused||c.flag)return null
 const {w,b}=readBalances()
 return {wtime:Math.max(1,Math.floor(w)),btime:Math.max(1,Math.floor(b)),winc:c.spec.winc,binc:c.spec.binc}
}
function clockStamp(ms){
 const sec=Math.ceil(ms/1000)
 return Math.floor(sec/3600)+':'+String(Math.floor(sec/60)%60).padStart(2,'0')+':'+String(sec%60).padStart(2,'0')
}
function recordTimeControl(spec){
 if(at!==0||path[0].kids.length)return
 const h=path[0].headers??={}
 delete h.WhiteTimeControl;delete h.BlackTimeControl;delete h.TimeControl
 if(spec.type!=='clock')return
 const field=c=>spec[c]/1000+'+'+spec[c+'inc']/1000
 if(field('w')===field('b'))h.TimeControl=field('w')
 else{h.WhiteTimeControl=field('w');h.BlackTimeControl=field('b')}
}
