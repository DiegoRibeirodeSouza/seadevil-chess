// Batida de peça no tabuleiro, calculada aqui mesmo. Um tampo de madeira não toca uma nota: vibra em dezenas de
// modos irregulares, e os agudos morrem antes dos graves. É isso que faz soar "toc" em vez de sino ou tambor.
// low e high: faixa das vibrações (Hz). body: onde fica o corpo do som. loss: quanto a madeira abafa. touch: contato da peça (s).
const woods=[
 {name:'Madeira',low:210,high:3600,body:520,loss:.05,touch:.00055},
 {name:'Encorpada',low:135,high:2600,body:310,loss:.047,touch:.0008},
 {name:'Clara',low:340,high:5200,body:900,loss:.042,touch:.00038}
]
// Toques de cada som: começo (s), força e altura.
const soundKinds={
 move:[[0,1,1]],
 capture:[[0,.75,1.32],[.034,1,.94]],
 castle:[[0,.85,1.05],[.105,1,.97]],
 check:[[0,1,1.45]],
 start:[[0,.8,1.1],[.14,1,1]],
 end:[[0,1,1],[.17,.9,.84]],
 talk:[[0,.42,1.7],[.09,.34,2]]
}
function chance(seed){return ()=>(seed=seed*16807%2147483647)/2147483647}
// take: cada batida sai um pouco diferente da outra, como na mão.
function synth(kind,rate,wood=woods[2],take=0){
 const hits=soundKinds[kind],data=new Float32Array(Math.ceil(rate*(hits.at(-1)[0]+.17)))
 const board=chance(4211),hand=chance(97+take*7919),modes=[]
 for(let k=0,n=34;k<n;k++){
  const f=wood.low*(wood.high/wood.low)**((k+board()*.9)/n)
  modes.push([f,(.35+board()*.65)*Math.exp(-(Math.log2(f/wood.body)**2)/1.9)*(board()<.5?-1:1)])
 }
 // Depois do toque a peça assenta: um segundo contato, bem mais fraco.
 const taps=hits.flatMap(([at,gain,pitch])=>[[at,gain,pitch],[at+.017+hand()*.004,gain*.16,pitch*1.12]])
 for(const [at,gain,pitch] of taps){
  const from=Math.round(at*rate),bend=pitch*(1+(hand()-.5)*.035)
  for(const [f0,force] of modes){
   const f=f0*bend,x=2*f*wood.touch,hit=Math.abs(1-x*x)<.02?.785:Math.cos(Math.PI*x/2)/(1-x*x)
   const long=1/(Math.PI*f*wood.loss+28),amp=force*hit*gain*(.8+hand()*.4),w=2*Math.PI*f/rate
   const end=Math.min(data.length,from+Math.ceil(rate*long*7))
   // Gira um ponto que encolhe, em vez de chamar seno e exponencial a cada amostra.
   const fade=Math.exp(-1/(rate*long)),c=Math.cos(w)*fade,d=Math.sin(w)*fade,ramp=rate*wood.touch
   for(let i=from,re=amp,im=0;i<end;i++){data[i]+=i-from<ramp?im*(i-from)/ramp:im;const next=re*c-im*d;im=re*d+im*c;re=next}
  }
  // O raspar do feltro, abafado.
  let soft=0
  for(let i=from;i<Math.min(data.length,from+rate*.02);i++){soft+=(hand()*2-1-soft)*.22;data[i]+=soft*gain*.55*Math.exp(-(i-from)/rate/.0035)}
 }
 const tail=Math.round(rate*.01)
 for(let i=0;i<tail;i++)data[data.length-1-i]*=i/tail
 const top=data.reduce((m,v)=>Math.max(m,Math.abs(v)),0)
 return data.map(v=>v/top*(kind==='check'?.6:.95))
}
let audio,buffers={},lastSound={}
function wakeSound(){
 if(!audio&&globalThis.AudioContext)audio=new AudioContext({latencyHint:'interactive'})
 if(audio?.state==='suspended')audio.resume().catch(()=>{})
 return audio
}
// De 0 a 100. Em 70, a batida sai como foi calculada; dali para cima, os picos são arredondados para não estalar.
// Até a 0.27 eram quatro degraus em cfg.volume: sem som, baixo, médio e alto. O médio, de fábrica, era baixo demais.
const loudness=()=>cfg.loud??([70,35,70,80][cfg.volume]??70)
const muted=()=>cfg.mute??cfg.volume===0
const volume=()=>muted()?0:loudness()
const soundGain=v=>(v/70)**1.6
// A Clara foi escolhida de ouvido, em 24/12/2026.
const wood=()=>woods[cfg.wood]?cfg.wood:2
let takes=0,rounder=null
// Até metade da força nada muda; acima disso a curva se deita e nunca passa do limite. A entrada chega pela metade.
function roundPeaks(){
 const node=audio.createWaveShaper(),n=2049,curve=new Float32Array(n)
 for(let i=0;i<n;i++){const x=(i/(n-1)*2-1)*2,a=Math.abs(x);curve[i]=Math.sign(x)*(a<.5?a:.5+.5*Math.tanh((a-.5)/.5))}
 node.curve=curve;node.oversample='2x';node.connect(audio.destination)
 return node
}
function prepare(id,kind,timbre,take){
 if(buffers[id])return
 const data=synth(kind,audio.sampleRate,woods[timbre],take)
 buffers[id]=audio.createBuffer(1,data.length,audio.sampleRate);buffers[id].copyToChannel(data,0)
}
// No primeiro clique ou tecla, os sons ficam prontos aos poucos, nas folgas. O primeiro lance não espera.
function warmSounds(){
 if(!volume()||!wakeSound()||!globalThis.requestIdleCallback)return
 const timbre=wood(),left=(cfg.knocks?['move','capture','castle','check']:['move']).flatMap(kind=>[0,1,2].map(take=>[timbre+kind+take,kind,timbre,take]))
 const step=()=>{const job=left.shift();if(job){prepare(...job);requestIdleCallback(step)}}
 requestIdleCallback(step)
}
for(const type of ['pointerdown','keydown'])globalThis.addEventListener?.(type,warmSounds,{once:true})
function sound(kind,level=volume(),timbre=wood()){
 if(!level)return
 const id=timbre+kind+(takes=(takes+1)%3)
 try{
  if(!wakeSound())return
  // Com a seta do teclado presa, os sons não se amontoam.
  const now=performance.now()
  if(now-(lastSound[kind]??-99)<45)return
  lastSound[kind]=now
  prepare(id,kind,timbre,takes)
  const source=audio.createBufferSource(),gain=audio.createGain()
  source.buffer=buffers[id];gain.gain.value=soundGain(level)
  source.connect(gain)
  if(level>70){rounder??=roundPeaks();gain.gain.value/=2;gain.connect(rounder)}else gain.connect(audio.destination)
  source.start()
 }catch(e){}
}
// ---- Volume: botão embaixo do tabuleiro, tecla M e Preferências. Os três mexem no mesmo ajuste.
const loudText=v=>v?v+'%':'Sem som'
function setSound(level,quiet=!level){if(level)cfg.loud=level;cfg.mute=quiet;put('cfg',cfg);soundUI()}
function toggleSound(){setSound(loudness(),!muted());if(!muted())sound('move');say(muted()?'Som desligado.':'Som ligado.')}
function soundUI(){
 const v=volume()
 $('soundBtn').innerHTML=icon(v?'Volume2':'VolumeX');$('soundBtn').title=(v?'Volume das peças: '+v+'%':'Som desligado')+' (M liga e desliga)'
 $('soundBtn').setAttribute('aria-label',$('soundBtn').title)
 $('soundMute').innerHTML=icon(v?'Volume2':'VolumeX');$('soundMute').title=v?'Desligar o som (M)':'Ligar o som (M)';$('soundMute').setAttribute('aria-label',$('soundMute').title)
 $('soundLevel').value=v;$('soundText').textContent=v?v+'%':'Mudo';$('soundLevel').setAttribute('aria-valuetext',loudText(v))
}
$('soundBtn').onclick=()=>{
 const box=$('soundBox')
 if(!box.hidden)return void(box.hidden=true)
 box.hidden=false;soundUI()
 const b=$('soundBtn').getBoundingClientRect()
 box.style.left=Math.max(8,Math.min(document.documentElement.clientWidth-box.offsetWidth-8,b.left+b.width/2-box.offsetWidth/2))+'px';box.style.top=b.top-box.offsetHeight-8+'px'
 $('soundLevel').focus({preventScroll:true})
}
$('soundLevel').oninput=()=>setSound(+$('soundLevel').value)
$('soundLevel').onchange=()=>sound('move')
$('soundMute').onclick=toggleSound
document.addEventListener('pointerdown',e=>{if(!$('soundBox').hidden&&!e.target.closest('#soundBox,#soundBtn'))$('soundBox').hidden=true},true)
document.addEventListener('focusin',e=>{if(!$('soundBox').hidden&&!e.target.closest('#soundBox,#soundBtn'))$('soundBox').hidden=true})
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('soundBox').hidden){e.stopImmediatePropagation();$('soundBox').hidden=true;$('soundBtn').focus({preventScroll:true})}},true)
globalThis.addEventListener?.('resize',()=>{$('soundBox').hidden=true})
// Uma batida só em qualquer lance, a não ser que a pessoa prefira ouvir a captura, o roque e o xeque.
function moveSound(san){
 if(!cfg.knocks)return sound('move')
 sound(san.startsWith('O-O')?'castle':san.includes('x')?'capture':'move')
 if(/[+#]/.test(san))setTimeout(sound,75,'check')
}
// Ao percorrer a partida: um passo à frente soa como o lance, o resto como uma peça pousando.
function stepSound(was){if(at!==was)at===was+1?moveSound(path[at].san):sound('move')}
soundUI()
