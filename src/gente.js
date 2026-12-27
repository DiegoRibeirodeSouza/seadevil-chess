// O que uma pessoa do nível escolhido jogaria aqui, segundo a Maia, ao lado do melhor lance do motor.
let crowdSeen=new WeakMap(),crowdTimer=null,crowdTicket=0,crowdRequest=null
const crowdLevel=()=>{const all=humans();return all.find(m=>m.id===cfg.crowd)||all[all.length>>1]}
// Durante uma partida, um treino ou um exercício isto seria uma dica.
const crowdOff=()=>!cfg.crowd||isCasa(base)||!native||!power||locked||!!live||mode==='play'||!!duel||pausedDuel||!!series&&!series.done||!!puzzle||!!drill||!!quiz||!!ending||!!trial||!!matchClock||reviewing
function crowd(){
 clearTimeout(crowdTimer);crowdRequest?.abort();crowdRequest=null
 const ticket=++crowdTicket,here=path[at]
 crowdUI()
 if(crowdOff()||view||ended||crowdSeen.get(here)?.id===cfg.crowd)return
 // Percorrendo depressa, só a posição em que a pessoa para é consultada.
 crowdTimer=setTimeout(async()=>{
  if(ticket!==crowdTicket||crowdOff()||view||ended||path[at]!==here)return
  const id=cfg.crowd,fen=g.fen()
  crowdRequest=new AbortController()
  let list=[]
  try{
   const r=await fetch('/analyse',{signal:crowdRequest.signal,method:'POST',headers:{'Content-Type':'application/json','X-Gambito':bridge},body:JSON.stringify({fen,ms:1000,limit:1,skill:3,initial:base,moves:path.slice(1,at+1).map(n=>n.m),clocks:null,motor:id})})
   const d=await r.json();if(d.travado)return
   list=Object.entries(d.chances||{}).sort((a,b)=>b[1]-a[1]).slice(0,4).filter(([,p],i)=>!i||p>=3)
  }catch{}
  if(ticket!==crowdTicket||path[at]!==here||id!==cfg.crowd||crowdOff())return
  crowdSeen.set(here,{id,list})
  crowdUI()
 },160)
}
function crowdUI(){
 const box=$('crowd'),off=crowdOff()
 box.hidden=off
 if(off)return
 const all=humans(),got=crowdSeen.get(path[at]),list=got?.id===cfg.crowd?got.list:null
 box.innerHTML='<select aria-label="Nível da pessoa" title="Segundo a Maia, treinada com partidas de pessoas no Lichess">'+all.map(m=>'<option value="'+m.id+'"'+(m.id===cfg.crowd?' selected':'')+'>'+esc(m.nome.replace('Maia ','Gente de '))+'</option>').join('')+'</select><span>'+(ended?'':!list?'':list.length?list.map(([u,p])=>{const m=new Chess(g.fen()).move(obj(u));return m?'<button data-u="'+u+'" title="Jogar '+local(m.san)+'. De cada 100 pessoas deste nível, '+Math.round(p)+' jogariam assim."><b>'+local(m.san)+'</b> '+Math.round(p)+'%</button>':''}).join(''):'A Maia não respondeu.')+'</span>'
 box.querySelector('select').onchange=e=>{cfg.crowd=e.target.value;put('cfg',cfg);crowd()}
 for(const b of box.querySelectorAll('[data-u]'))b.onclick=()=>move(obj(b.dataset.u))
}
async function toggleCrowd(){
 if(cfg.crowd){cfg.crowd='';put('cfg',cfg);crowd();return}
 if(!dados)return say('Isto precisa do programa instalado.')
 if(!humans().length)try{await loadMotors()}catch{}
 const m=crowdLevel()
 if(!m){say('Baixe a Maia, na lista de motores.');return openMotors()}
 cfg.crowd=m.id;put('cfg',cfg);crowd()
}
// A lista de motores chega depois da página. Um nível que não existe mais sai da preferência.
if(dados&&cfg.crowd)loadMotors().then(()=>{if(!humans().some(m=>m.id===cfg.crowd)){cfg.crowd='';put('cfg',cfg)}crowd()}).catch(()=>{})
