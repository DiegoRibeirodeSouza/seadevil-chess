const workerURL=URL.createObjectURL(new Blob([workerCode],{type:'text/javascript'}))
const recentAnalysis=new Map()
// A força do adversário em pontos. TOP é a força toda do motor. Até a 0.47 eram quatro níveis, de 0 a 3, e até a 0.50 a força toda era 3200: os dois continuam valendo nas partidas guardadas.
const TOP=4000
const strength=v=>v<4?[1320,1950,2850,TOP][v]:v===3200?TOP:Math.max(400,Math.min(TOP,v))
const strengthName=v=>v>=TOP?'Força máxima':v<700?'Aprendendo':v<1100?'Iniciante':v<1500?'Casual':v<1900?'Clube':v<2300?'Forte':v<2700?'Muito forte':v<3000?'Mestre':v<3300?'Grande mestre':'Quase imbatível'
const strengthText=v=>v>=TOP?strengthName(v):v+' · '+strengthName(v)
// A posição que o programa se negou a analisar: é de uma partida por correspondência combinada sem motor.
let guarded=null
function request(fen,ms,limit,callback,skill=-1,idx=at,forDuel=false){
 guarded=null
 // Só o nível mais forte administra o próprio relógio. Nos outros a resposta é rápida, como sem relógio.
 const clocks=skill>=0&&strength(skill)>=TOP?uciBalances():null
 // idx negativo: posição avulsa, sem o histórico da partida.
 const initial=idx<0?fen:base,moves=path.slice(1,idx+1).map(n=>n.m)
 limit=Math.min(limit,new Chess(fen).raw.moves().length)
 // No duelo cada lado tem o seu motor. O adversário do usuário é o motor padrão, que tem níveis, ou a Maia.
 const casa=isCasa(fen)
 let motor=!native?'':casa?forDuel?duelMotor(fen.split(' ')[1]):skill<0?casaMotor()?.id||'':casaRival()?.id||'':forDuel?duel?.spec.engines?.[fen.split(' ')[1]]||'':skill<0?cfg.engine||'':rival
 // O motor básico da página só sabe xadrez comum.
 if(casa&&!motor){const id=setTimeout(()=>callback({done:true,lines:[]}),0);return ()=>clearTimeout(id)}
 const cacheKey=JSON.stringify([native,motor,initial,moves,fen,ms,limit])
 if(skill===-1&&recentAnalysis.has(cacheKey)){
  const id=setTimeout(()=>callback(recentAnalysis.get(cacheKey)),0)
  return ()=>clearTimeout(id)
 }
 const original=callback,wasNative=native,wanted=motor
 callback=data=>{
  if(skill===-1&&data.done&&data.lines?.length&&native===wasNative&&motor===wanted){
   if(recentAnalysis.size>=128)recentAnalysis.delete(recentAnalysis.keys().next().value)
   recentAnalysis.set(cacheKey,data)
  }
  if(data.engine&&!casa)motorNames[motor]=data.engine.slice(0,32)
  original(data)
 }
 let worker,off=false,ctrl=new AbortController(),timer
 function begin(){
  worker=new Worker(workerURL)
  worker.onmessage=e=>{if(!off)callback(e.data);if(e.data.done)worker.terminate()}
  worker.onerror=()=>{if(!off){say('Falha no motor local.');callback({done:true,lines:[]})}worker.terminate()}
  worker.postMessage({fen,ms,limit,depth:skill<0||strength(skill)>=2600?7:strength(skill)<800?1:strength(skill)<1500?2:strength(skill)<2100?3:5})
 }
 const receive=data=>{
  if(off)return
  if(data.travado||locked){off=true;locked=true;rows=[];lines();if(forDuel)pauseDuel(lockText);return}
  if(data.guardada!==undefined){off=true;rows=[];const why=guardText(data.guardada);guarded=[fen,why];lines();if(forDuel)pauseDuel(why);else say(why);return}
  if(!data.lines?.length)throw Error()
  callback(data)
 }
 // Resultados parciais chegam em linhas. Se várias vierem juntas, só a última interessa.
 async function follow(r){
  const reader=r.body.getReader(),decoder=new TextDecoder()
  let text='',finished=false
  while(!off){
   const part=await reader.read()
   if(part.done)break
   const list=(text+decoder.decode(part.value,{stream:true})).split('\n')
   text=list.pop()
   if(!list.length||off)continue
   const data=JSON.parse(list.at(-1))
   finished=!!data.done;receive(data)
  }
  if(!finished&&!off)throw Error()
 }
 const send=()=>fetch('/analyse',{method:'POST',signal:ctrl.signal,headers:{'Content-Type':'application/json','X-Gambito':bridge},body:JSON.stringify({fen,ms,limit,skill,initial,moves,clocks,motor,limpo:skill>=0&&!cfg.slips,stream:skill<0||forDuel,refletir:forDuel&&!!duel?.spec.ponder})})
  .then(r=>r.headers.get('Content-Type')==='application/x-ndjson'?follow(r):r.json().then(data=>receive({...data,done:true})))
  .catch(()=>{if(!off&&!locked){if(forDuel){callback({done:true,lines:[]});return}
   if(casa){say(nameOf(motor)+' não respondeu.');callback({done:true,lines:[]});return}
   if(motor&&skill>=0){say(nameOf(motor)+' não respondeu. O motor padrão assume a partida.');motor=rival='';render();return send()}
   if(motor){say(nameOf(motor)+' não respondeu. A análise voltou ao motor padrão.');motor='';useMotor('');return send()}
   native=false;say('Stockfish indisponível. Usando o motor local.');strips();begin()}})
 if(native)send()
 else timer=setTimeout(begin,45)
 return ()=>{off=true;clearTimeout(timer);worker?.terminate();ctrl.abort()}
}
// O melhor resultado de cada posição visitada volta à tela na hora.
let seen=new WeakMap(),evDepth=new WeakMap()
// As três linhas que a análise funda deixou guardadas, por posição: [avaliação para as brancas, lances].
const keptLines=new WeakMap()
// Análise desligada e ninguém jogando: o servidor pode soltar a memória dos motores. Eles voltam no próximo uso.
let restTimer=null
const engineWanted=()=>!!duel||reviewing||!!drill||!!quiz||!!ending||!!puzzle||!!threat||power||mode==='play'&&!ended&&!live
function restEngines(){
 clearTimeout(restTimer)
 if(native&&dados)restTimer=setTimeout(()=>{if(!engineWanted()&&!locked)ask('descansar').catch(()=>{})},2500)
}
// Análises prontas do Lichess: a posição do tabuleiro vai para lá e volta avaliada, se ele a tiver. O motor daqui continua.
const cloud=new Map()
let cloudWait=null,cloudRest=0
const cloudOn=()=>!!cfg.cloud&&!!dados&&!isCasa(base)
function askCloud(place,key,use){
 const fen=g.fen(),n=Math.min(cfg.n,g.raw.moves().length),name=n+'|'+fen.split(' ').slice(0,4).join(' ')
 const take=d=>{if(d.lines.length>=n&&path[at]===place&&key===searchKey()&&power&&!locked&&!threat&&!view)use(d)}
 if(cloud.has(name))return void setTimeout(()=>take(cloud.get(name)),0)
 if(performance.now()<cloudRest)return
 // Quem passa depressa pelos lances não dispara uma consulta por lance.
 cloudWait=setTimeout(async()=>{
  let d
  try{d=await ask('nuvem',{fen,n})}catch{return}
  if(d.pausa){cloudRest=performance.now()+30000;return}
  const b=new Chess(fen)
  // O Lichess escreve o roque como rei toma torre.
  const castle=pv=>{const c=new Chess(b.fen()),out=[];for(const u of pv){const m=c.move(obj(plainCastle(c,u)));if(!m)break;out.push(m.from+m.to+(m.promotion||''))}return out}
  const got={lines:d.linhas.map(l=>({...l,pv:castle(l.pv)})).filter(l=>l.pv.length),depth:d.prof,cloud:true}
  if(cloud.size>=300)cloud.delete(cloud.keys().next().value)
  cloud.set(name,got);take(got)
 },220)
}
const plainCastle=(b,u)=>b.get(u.slice(0,2))?.type==='k'&&{e1h1:'e1g1',e1a1:'e1c1',e8h8:'e8g8',e8a8:'e8c8'}[u]||u
function toggleCloud(on=!cfg.cloud){
 cfg.cloud=on;put('cfg',cfg);cloudRest=0;seen=new WeakMap()
 say(on?'Análises prontas ligadas. A posição do tabuleiro é enviada ao Lichess.':'Análises prontas desligadas. Só os seus motores analisam.')
 think()
}
function think(){
 clearTimeout(cloudWait)
 restEngines()
 running?.();running=null;rows=[]
 const place=path[at],key=searchKey()
 let shown=!ended&&power&&!computer()&&!duel&&!puzzle&&!reviewing&&!matchClock?.paused&&seen.get(place)
 if(shown?.key!==key)shown=null
 // A posição já analisada mostra na hora o que ficou guardado; o motor continua dali.
 if(!shown&&!ended&&power&&!computer()&&!duel&&!puzzle&&!reviewing&&!threat&&keptLines.has(place))shown={key,depth:15,lines:keptLines.get(place).slice(0,cfg.n).map(([v,pv])=>({score:v*(g.turn()==='w'?1:-1),pv}))}
 if(shown)rows=shown.lines
 lines(shown?.depth,false);arrows();crowd()
 if(matchClock?.paused||view)return
 startTick()
 if(duel){duelTurn();return}
 if(locked||measuring||ended||reviewing||(!power&&!computer())||puzzle||drill||quiz)return
 if(isCasa(base)&&(casaMissing()||!motorsKnown)){
  // A lista de motores chega depois da página.
  if(native&&dados&&!motorsKnown)loadMotors().catch(()=>{})
  return
 }
 const began=performance.now()
 let finished=false
 const force=strength(level),brief=force>3200?2500:Math.round(260+(force-400)*.25)
 let bot=computer(),fen=g.fen(),n=bot?force<1500?5:force<2100?3:1:cfg.n
 running=request(fen,bot?(matchClock?force<TOP?Math.min(clockBudget(),brief):clockBudget():ending?700:force<TOP?brief:2200):cfg.ms,n,show,bot?level:-1)
 if(!bot&&cloudOn())askCloud(place,key,data=>show({...data,done:finished}))
 function show(data){
  if(!data.lines?.length){
   if(data.done&&bot){clearClocks();mode='analysis';remember();render();say('Motor indisponível. Partida aberta para análise.')}
   return
  }
  if(bot){
   if(data.done&&computer()){
    if(ending)judgeEnding(data.lines[0].score)
    let idx=native?0:Math.floor(Math.random()**(force<1500?1:2)*data.lines.length)
    const u=data.lines[idx].pv[0],here=path[at],wait=isMaia(rival)||native&&force>=1900&&force<TOP&&!cfg.slips?650-(performance.now()-began):0
    if(wait<=0)return void move(obj(u),true)
    // A Maia responde na hora. Uma pausa curta deixa ver o lance.
    const timer=setTimeout(()=>{if(path[at]===here&&computer())move(obj(u),true)},wait)
    running=()=>clearTimeout(timer)
   }
   return
  }
  if(data.cloud){if(shown?.key===key&&data.depth<=shown.depth)return}
  else finished=!!data.done
  // Uma busca nova começa rasa. Ela só substitui o que está na tela quando o alcança.
  if(shown&&key===searchKey()&&data.depth<shown.depth){
   if(!data.done)return
   data={...shown,done:true}
  }
  seen.set(place,shown={key:searchKey(),lines:data.lines,depth:data.depth,cloud:!!data.cloud})
  rows=data.lines
  // Busca rasa muda de ideia a cada instante. A avaliação só troca quando a nova alcança a que já estava.
  const enough=evDepth.get(place)??(place.ev==null?12:18)
  if(rows[0].score!=null&&(data.done&&!(path[0].judged&&data.depth<enough)||data.depth>=enough)){place.ev=rows[0].score*(g.turn()==='w'?1:-1);place.by=undefined;evDepth.set(place,Math.min(data.depth||0,40))}
  if(data.done){remember();historyUI()}
  lines(data.depth,data.done);arrows();meter();graph()
 }
}
function scoreText(v){
 if(v==null)return '—'
 if(Math.abs(v)===30000)return 'Mate'
 // Vitória certa pela tabela de finais, sem a conta dos lances até o mate.
 if(Math.abs(v)>=19000&&Math.abs(v)<=20000)return 'Ganho'
 if(Math.abs(v)>=29000)return (v<0?'−':'')+'M'+Math.ceil((30000-Math.abs(v))/2)
 return (v>0?'+':'')+comma((v/100).toFixed(2)).replace('-','−')
}
// Quem está melhor, para a cor da placa. Até 0,2 peão conta como igual.
function side(v){return v==null||Math.abs(v)<20?'':v>0?'w':'b'}
// Entre um lance e outro, a barra fica onde estava até chegar a avaliação da nova posição.
let steady={}
function meter(){
 let v=power?path[at].ev:null,waiting=false
 // Entre motores diferentes, o número grande é sempre de quem está com a vez.
 if(v==null&&rivals()&&(v=duelView(g.turn()))!=null)waiting=true
 if(steady.root!==path[0])steady={root:path[0]}
 if(v!=null)steady.v=v
 else if(power&&!ended&&!puzzle&&steady.v!=null){v=steady.v;waiting=true}
 const pc=barHeight(v)
 drawRivals()
 $('eval').style.flexDirection=flip?'column-reverse':'column'
 $('eval').style.justifyContent='end';$('wBar').style.height=pc+'%'
 $('score').textContent=v==null?'—':scoreText(v);$('score').className=side(v)+(waiting?' wait':'')
}
let lastDepth,lastDone
// Não troca os botões entre apertar e soltar o mouse, o que perderia o clique.
let holding=false
$('lines').onpointerdown=()=>{holding=true}
for(const type of ['pointerup','pointercancel'])document.addEventListener(type,()=>{if(holding)setTimeout(()=>{holding=false;lines(lastDepth,lastDone)},0)})
function lines(d,done){
 lastDepth=d;lastDone=done
 if(holding)return
 const shown=rows
 $('engineName').textContent=puzzle?'Treino tático':native?duel?duelName(g.turn()):computer()?foeName():analystName():isCasa(base)?'Crazyhouse':'Motor local'
 const judge='Avaliação de '+(puzzle?'Seadevil':$('engineName').textContent)
 if($('eval').title!==judge){$('eval').title=judge;$('score').title=judge+'. Valores positivos favorecem as brancas.'}
 const far=!!d&&!!shown.length&&cloudOn()&&!!seen.get(path[at])?.cloud&&seen.get(path[at]).lines===shown
 $('depth').textContent=d?d>99?'Mate forçado':(far?'Lichess · ':'Prof. ')+d+(done?'':'…'):''
 $('depth').title=far?'Análise pronta do Lichess, com esta profundidade. O seu motor continua, e assume se for mais fundo.':''
 $('lines').style.setProperty('--n',duel?1:power?cfg.n:1)
 $('threat').disabled=locked||!power||!!ended||!!duel||!!drill||!!quiz||!!puzzle||reviewing||computer()
 $('threat').setAttribute('aria-pressed',!!threat)
 $('power').disabled=locked||!!drill||!!trial&&trial.side!=='both'||!!duel||!!matchClock||!!puzzle||!!ending||!!quiz||reviewing;$('power').setAttribute('aria-checked',power)
 arrowsUI()
 $('nums').innerHTML=[1,2,3,4,5].map(i=>'<button title="'+i+(i>1?' variantes':' variante')+'" aria-pressed="'+(i===cfg.n)+'" class="'+(i===cfg.n?'active':'')+'">'+i+'</button>').join('')
 ;[...$('nums').children].forEach((button,i)=>{button.disabled=!!duel||!!matchClock;button.onclick=()=>{cfg.n=i+1;put('cfg',cfg);think()}})
 const lacks=casaMissing()&&(power||computer())&&!locked&&!puzzle,status=lacks?native&&dados?'Para analisar crazyhouse, baixe o Fairy-Stockfish. São '+bigSize(60868443)+', uma vez só.':'A análise de crazyhouse precisa do programa instalado.':locked?liveOn()?'Análise desligada até a partida acabar.':lockText:guarded?.[0]===g.fen()&&power&&!rows.length?guarded[1]:threat?threat.text:drill?drill.guided&&drill.state==='done'?'Setas: verde é o melhor lance, vermelha é o da partida.':'Sem sugestões enquanto você procura o lance.':quiz?quiz.state==='done'?'Use Analisar para ver esta posição com o motor.':'Sem sugestões enquanto você procura o lance.':matchClock?.paused&&!ended?'Relógio pausado. Use o botão de retomada para continuar.':puzzle?(ended?'Você encontrou o mate!':'Encontre o mate em um lance.'):(ended|| (reviewing?afterReview?'Preparando as perguntas…':'Revisando a partida…':computer()?'Adversário calculando…':ending?'Sem sugestões durante o exercício. Use Dica se precisar.':trial&&!power?'Sem sugestões durante a tentativa.':!power?'Análise pausada. Ligue o motor para ver os lances.':!rows.length?duel?'Calculando o próximo lance…':'Calculando variantes…':''))
 $('lines').innerHTML=status?'<div class="hint">'+esc(status)+'</div>'+(lacks&&native&&dados?'<button class="secondary" id="getCasa">Ver os motores de crazyhouse</button>':''):rows.map((l,i)=>{
  const b=new Chess(g.fen()),san=[]
  for(const move of l.pv.slice(0,14)){let m=b.move(obj(move));if(!m)break;san.push(local(m.san))}
  const v=l.score==null?null:l.score*(g.turn()==='w'?1:-1)
  return '<div class="suggestion"><button class="line" style="--c:'+(cfg.sequence&&i?'#77766f':colors[i])+'" title="Jogar '+san[0]+' · '+san.join(' ')+'"><b class="'+side(v)+'">'+scoreText(v)+'</b><span><strong>'+san[0]+'</strong> '+san.slice(1).join('  ')+'</span></button>'+(mode==='analysis'&&!duel?'<button class="previewBtn" title="Explorar variante '+(i+1)+'" aria-label="Explorar variante '+(i+1)+'">'+icon('Waypoints')+'</button>':'')+'</div>'
 }).join('')
 if(lacks&&$('getCasa'))$('getCasa').onclick=openMotors
 ;[...$('lines').querySelectorAll('.line')].forEach((button,i)=>button.onclick=()=>duel?pauseDuel():move(obj(shown[i].pv[0])))
 ;[...$('lines').querySelectorAll('.previewBtn')].forEach((button,i)=>button.onclick=()=>showPV(shown[i].pv.slice()))
}
// Ameaça: o que o adversário faria se jogasse agora.
let threat=null
$('threat').onclick=()=>{
 if(threat){threat=null;think();return}
 if(g.in_check())return say('O rei está em xeque. Essa já é a ameaça.')
 const f=g.fen().split(' ');f[1]=opp(f[1]);f[3]='-'
 const fen=f.join(' '),b=new Chess(fen)
 if(!b.moves().length)return say('O adversário não teria lance.')
 running?.();const mine=threat={text:'Procurando a ameaça…'}
 lines();arrows()
 running=request(fen,Math.min(cfg.ms,1500),1,data=>{
  if(threat!==mine||!data.lines?.length)return
  const {pv,score}=data.lines[0],c=new Chess(fen),list=[]
  for(const u of pv.slice(0,7)){const m=c.move(obj(u));if(!m)break;list.push(local(m.san))}
  mine.pv=pv;mine.text='Se fosse a vez das '+cnl(f[1])+': '+list.join(' ')+'  ('+scoreText(score*(f[1]==='w'?1:-1))+')'
  lines(data.depth,data.done);arrows()
 },-1,-1)
}
$('power').onclick=()=>{power=!power;remember();think();meter();historyUI()}
function arrowsUI(){
 $('showArrows').setAttribute('aria-pressed',wantArrows());$('duelArrows').setAttribute('aria-pressed',wantArrows())
 $('duelArrows').hidden=!duel;$('duelArrows').innerHTML=icon('MoveUpRight')+(wantArrows()?['Seta: o lance','Setas: raciocínio','Setas: alternativas'][duelKind()]:'Sem setas')
}
$('duelArrows').onclick=openDuelArrows
$('showArrows').onclick=()=>{
 if(duel)cfg.duelArrows=!wantArrows();else cfg.arrows=!cfg.arrows
 put('cfg',cfg);arrowsUI();arrows()
}
