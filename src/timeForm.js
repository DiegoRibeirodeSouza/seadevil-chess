const quickTimes=[[1,0],[3,0],[3,2],[5,0],[5,3],[10,0],[15,10],[30,0],[90,30]]
function defaultDuel(){return cfg.duelTime||{type:'fixed',ms:cfg.duelMs||1000,delay:380}}
function timeFields(){
 return '<section class="timeForm" id="timing"><div class="timeTitle">'+icon('Clock3')+'Tempo de jogo</div>'+
 '<div class="timeModes"><button id="tcNone">Sem relógio</button><button id="tcFixed">Por lance</button><button id="tcClock">Por jogador</button></div>'+
 '<div id="fixedSection"><label>Limite de cálculo por lance (segundos)<input id="moveSecs" type="number" min="0.1" max="120" step="0.1"></label>'+
 '<div class="quick">'+[0.5,1,2,3,5,10,30,60].map((t,i)=>'<button id="fix'+i+'">'+comma(t)+' s</button>').join('')+'</div></div>'+
 '<div id="gameSection"><div class="quick presets">'+quickTimes.map(([m,i],n)=>'<button id="preset'+n+'">'+m+' + '+i+'</button>').join('')+'</div>'+
 '<div class="timeGrid"><label id="whiteLabel"><span id="whiteText">Minutos por lado</span><input type="number" id="whiteMin" step="0.1" min="0.1" max="360"></label><label>Incremento (s)<input type="number" id="whiteInc" min="0" max="300" step="1"></label></div>'+
 '<label class="split"><input id="splitTimes" type="checkbox">Tempos diferentes para brancas e pretas</label>'+
 '<div id="blackFields" class="timeGrid"><label>Pretas (min)<input type="number" id="blackMin" step="0.1" min="0.1" max="360"></label><label>Incremento (s)<input type="number" id="blackInc" min="0" max="300" step="1"></label></div>'+
 '</div>'+
 '<div id="duelists"><div class="timeGrid"><label>Brancas<select id="engW"></select></label><label>Pretas<select id="engB"></select></label></div><button type="button" id="moreMotors">Baixar outros motores</button><label class="keep"><input type="checkbox" id="ponder">Cada motor também calcula na vez do outro</label><p class="warn" id="ponderWarn" hidden>Isto dobra o trabalho do computador: os dois motores calculam ao mesmo tempo, cada um com metade dos núcleos. Desligado, só um calcula por vez.</p></div>'+
 '<label id="delayBox">Pausa para observar o lance<select id="watchDelay"><option value="0">Sem pausa</option><option value="380">Breve · 0,38 s</option><option value="1000">1 segundo</option><option value="2000">2 segundos</option><option value="3000">3 segundos</option><option value="5000">5 segundos</option><option value="10000">10 segundos</option></select></label>'+
 '<small id="timeInfo"></small><div class="bad" role="alert" id="timeError"></div></section>'
}
function bindTimes(kind,spec){
 const isDuel=kind==='duel'
 let type=spec.type
 const use=t=>{
  type=t
  $('fixedSection').hidden=t!=='fixed'
  $('gameSection').hidden=t!=='clock'
  for(const [id,val] of [['tcNone','none'],['tcFixed','fixed'],['tcClock','clock']]){
   $(id).setAttribute('aria-pressed',String(val===type))
  }
  $('timeError').textContent=''
  $('timeInfo').textContent=t==='fixed'?'O motor pode responder antes do limite. A pausa controla a velocidade de exibição.':t==='clock'?(isDuel?'A pausa de exibição não consome o relógio.':'O relógio começa ao abrir o tabuleiro.'):'Jogue sem limite de tempo.'
 }
 $('tcNone').hidden=isDuel;$('tcFixed').hidden=!isDuel;$('delayBox').hidden=!isDuel;$('duelists').hidden=true
 if(isDuel)bindDuelists(spec.engines)
 $('ponder').checked=!!spec.ponder
 $('ponder').onchange=()=>{$('ponderWarn').hidden=!$('ponder').checked};$('ponder').onchange()
 $('tcNone').onclick=()=>use('none');$('tcFixed').onclick=()=>use('fixed');$('tcClock').onclick=()=>use('clock')
 // Marca o ritmo pronto que corresponde aos campos.
 const mark=()=>{
  const v=id=>+$(id).value
  ;[0.5,1,2,3,5,10,30,60].forEach((t,i)=>$('fix'+i).setAttribute('aria-pressed',String(v('moveSecs')===t)))
  quickTimes.forEach(([m,i],n)=>$('preset'+n).setAttribute('aria-pressed',String(!split.checked&&v('whiteMin')===m&&v('whiteInc')===i)))
 }
 $('moveSecs').value=(spec.ms||1000)/1000
 $('watchDelay').value=String(spec.delay??380)
 $('whiteMin').value=(spec.w||300000)/60000;$('whiteInc').value=(spec.winc||0)/1000
 $('blackMin').value=(spec.b||300000)/60000;$('blackInc').value=(spec.binc||0)/1000
 const split=$('splitTimes')
 split.checked=spec.w!==spec.b||spec.winc!==spec.binc
 split.onchange=()=>{
  $('blackFields').hidden=!split.checked
  $('whiteText').textContent=split.checked?'Brancas (min)':'Minutos por lado'
  mark()
 }
 for(const id of ['moveSecs','whiteMin','whiteInc'])$(id).oninput=mark
 split.onchange()
 ;[0.5,1,2,3,5,10,30,60].forEach((t,i)=>$('fix'+i).onclick=()=>{$('moveSecs').value=t;mark()})
 quickTimes.forEach(([m,i],n)=>$('preset'+n).onclick=()=>{
  $('whiteMin').value=$('blackMin').value=m
  $('whiteInc').value=$('blackInc').value=i
  split.checked=false;split.onchange()
 })
 use(type)
 return ()=>{
  const delay=+$('watchDelay').value,sides=isDuel&&native&&dados?{engines:{w:$('engW').value,b:$('engB').value},ponder:$('ponder').checked}:{}
  if(type==='none')return {type}
  function number(id,min,max,unit){
   const el=$(id),v=Number(el.value)
   if(el.value===''||!Number.isFinite(v)||v<min||v>max||!el.checkValidity()){
    el.focus();throw Error('Informe um valor válido entre '+min.toLocaleString(lingua)+' e '+max+' '+unit+'.')
   }
   return v
  }
  try{
   if(type==='fixed')return {type,delay,...sides,ms:Math.round(number('moveSecs',0.1,120,'segundos')*1000)}
   const w=Math.round(number('whiteMin',0.1,360,'minutos')*60000),winc=number('whiteInc',0,300,'segundos')*1000
   const b=split.checked?Math.round(number('blackMin',0.1,360,'minutos')*60000):w
   const binc=split.checked?number('blackInc',0,300,'segundos')*1000:winc
   return {type,w,winc,b,binc,delay,...sides}
  }catch(e){$('timeError').textContent=e.message;return null}
 }
}
// Enquanto o diálogo está aberto, o adversário sem relógio espera.
function holdComputer(){
 if(mode!=='play'||!computer()||matchClock)return
 running?.();running=null
 $('modal').addEventListener('close',()=>{if(mode==='play'&&computer()&&!matchClock)think()},{once:true})
}
function configureDuel(){
 if(ended||puzzle||reviewing)return
 if(duel)pauseDuel()
 holdComputer()
 modal('Máquina joga os dois lados','<small>'+cn(g.turn())+' jogam primeiro. A continuação parte da posição atual.</small>'+timeFields()+
 (matchClock?'<small>Iniciar com outro tempo reinicia os dois relógios nesta posição.</small>':'')+
 '<button class="primary" id="launchDuel" data-i="Play">Iniciar desta posição</button>')
 const read=bindTimes('duel',defaultDuel())
 $('launchDuel').onclick=()=>{
  const spec=read();if(!spec)return
  cfg.duelTime=spec;put('cfg',cfg);closeModal();series=null;startDuel(spec)
 }
}
