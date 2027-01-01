// Motores instalados, catálogo para baixar e escolha de quem analisa e de quem duela.
let motorList=[],motorCatalog=[],tables={}
// Na janela de partida nova, a variante escolhida ali vale mais que a do tabuleiro.
let setCasa=null,casaMark=''
const motorNames={}
const nameOf=id=>motorNames[id||'']||id?.match(/^maia-(\d+)$/)?.[0].replace('maia-','Maia ')||motorList.find(m=>id?m.id===id:m.principal)?.nome||(!id&&native?'Stockfish':id===cfg.engine&&cfg.engineName||'Motor')
async function loadMotors(){
 const d=await ask('motores')
 motorList=d.motores;motorCatalog=d.catalogo;tables=d.tabelas||{}
 for(const m of motorList)motorNames[m.principal?'':m.id]=m.nome
 const mark=casaMotors().map(m=>m.id).join(),news=!motorsKnown||mark!==casaMark
 motorsKnown=true;casaMark=mark
 // Chegou o motor da variante que está no tabuleiro: a análise começa sozinha.
 if(news&&isCasa(base)&&path.length&&!view){strips();think()}
 return d
}
// Escolha do adversário: o motor, com a força na régua, ou a Maia, que imita jogadores de 1100 a 1900.
const humans=()=>motorList.filter(m=>m.grupo==='maia')
const isMaia=id=>/^maia-/.test(id||'')
// Quem pode jogar contra a pessoa nesta variante. O motor padrão tem o nome vazio.
const foeMotors=crazy=>crazy?casaMotors():motorList.filter(m=>!m.grupo&&!m.variante).sort((a,b)=>b.principal-a.principal||(b.forca||0)-(a.forca||0))
// Só o Stockfish sabe imitar jogadores fracos. Os outros enfraquecem pensando menos, e abaixo de 1900 deixam de ser confiáveis.
const foeRange=(m,crazy)=>crazy?[400,3200]:[m&&!m.regua?1900:400,m?.forca?Math.ceil(m.forca/50)*50:3800]
const forceOf=id=>{const r=$(id),v=+r.value;return v>=+r.max?TOP:v===3200?3250:v}
const forceText=r=>{const v=+r.value;return v>=+r.max?'Força máxima'+(+r.dataset.real?' · '+r.dataset.real:''):strengthText(v===3200?3250:v)}
const forceSlider=(id,now)=>{const v=strength(now);return '<div class="ruler force"><label for="'+id+'">Força do adversário</label><output id="'+id+'Text" for="'+id+'">'+strengthText(v)+'</output><input type="range" id="'+id+'" data-force min="400" max="3800" step="50" value="'+Math.min(3800,v)+'" aria-valuetext="'+strengthText(v)+'"><small id="'+id+'Hint"></small></div>'}
function forceTold(r,id=r.id){const t=forceText(r),how=$(id+'Style');$(id+'Text').textContent=t;r.setAttribute('aria-valuetext',t);if(how?.parentElement)how.parentElement.hidden=!styleFits(r)}
// Os dois jeitos de enfraquecer só existem juntos na faixa que o Stockfish imita.
const styleFits=r=>r.dataset.styles==='1'&&+r.value>=1900&&+r.value<=3150
document.addEventListener('input',e=>{const r=e.target;if(r?.dataset?.force!=null)forceTold(r)})
function foeFields(id,now,foe=''){
 const can=native&&dados,maia=isMaia(foe)
 return '<div class="foe" id="'+id+'Box">'+(can?options(id+'Kind','Adversário',['Motor','Maia, joga como gente'],+maia)+
  '<div id="'+id+'Pick"><label for="'+id+'Motor">Qual motor</label><div class="foePick"><select id="'+id+'Motor"><option value="'+esc(maia?'':foe)+'">'+esc(nameOf(maia?'':foe))+'</option></select><button type="button" class="secondary" id="'+id+'Tune" title="Memória, núcleos e as outras opções deste motor">'+icon('Settings2')+'Ajustes</button></div></div>':'')+forceSlider(id,now)+
  (can?options(id+'Style','Como ele fica mais fraco',['Pensa menos','Comete descuidos'],+!!cfg.slips,['Joga o melhor que vê, mas olha poucas posições','Às vezes escolhe de propósito um lance pior'])+
  '<label id="'+id+'Maia" hidden>Nível da Maia<select id="'+id+'Rating">'+[1100,1200,1300,1400,1500,1600,1700,1800,1900].map(n=>'<option value="maia-'+n+'"'+('maia-'+n===(maia&&foe||cfg.maia||'maia-1500')?' selected':'')+'>'+n+'</option>').join('')+'</select></label><div id="'+id+'Get" hidden><small>A Maia ainda não está neste computador.</small><button type="button" id="'+id+'Load" class="secondary">Baixar a Maia</button></div>':'')+'</div>'
}
function bindFoe(id,again=()=>newGame()){
 if(!$(id+'Kind'))return ()=>''
 const crazy=()=>setCasa??isCasa(base),r=$(id),pick=$(id+'Motor')
 let known=null
 // A Maia só joga xadrez comum.
 if(isCasa(base)){choose(id+'Kind',0);$(id+'Kind').parentElement.hidden=true}
 const chosen=()=>foeMotors(crazy()).find(m=>m.principal&&!crazy()?!pick.value:m.id===pick.value)
 const fit=()=>{
  const m=chosen(),[lo,hi]=foeRange(m,crazy()),full=+r.value>=+r.max,v=+r.value
  r.dataset??={};r.min=lo;r.max=hi;r.value=full?hi:Math.max(lo,Math.min(hi-50,v))
  r.dataset.real=!crazy()&&m?.forca||'';r.dataset.styles=+(!crazy()&&(!m||!!m.regua))
  const hint=$(id+'Hint');if(hint)hint.textContent=crazy()?'':lo>400?'Este motor não sabe imitar jogadores fracos: a régua dele começa em '+count(lo)+'.':'Os números seguem a lista dos motores, medida entre programas. Contra gente, a mesma força pode parecer outra.'
  forceTold(r,id)
 }
 const show=()=>{
  if(!$(id+'Kind'))return
  if(motorsKnown&&known!==crazy()){
   const list=foeMotors(crazy()),now=crazy()?casaRival()?.id:pick.value||cfg.foe||''
   known=crazy()
   if(list.length){pick.innerHTML=list.map(m=>'<option value="'+(m.principal&&!known?'':m.id)+'">'+esc(m.nome)+(m.forca?' · '+m.forca:'')+'</option>').join('');pick.value=now;if(pick.selectedIndex<0)pick.selectedIndex=0}
  }
  const on=$(id+'Kind').value==='1',ready=humans().length>0
  r.parentElement.hidden=$(id+'Pick').hidden=on;$(id+'Maia').hidden=!on||!ready;$(id+'Get').hidden=!on||ready
  fit();if(on)$(id+'Style').parentElement.hidden=true
 }
 $(id+'Kind').onchange=show;pick.onchange=fit;$(id+'Load').onclick=openMotors
 $(id+'Tune').onclick=()=>{const m=chosen();if(!m)return;keep();cfg.lastForce=forceOf(id);put('cfg',cfg);tuneMotor(m,again)}
 const keep=()=>{if(crazy())cfg.casaFoe=pick.value;else cfg.foe=pick.value;cfg.slips=$(id+'Style').value==='1';put('cfg',cfg)}
 show();loadMotors().then(show).catch(()=>{})
 const read=()=>{
  if($(id+'Kind').value!=='1'||crazy()){keep();return crazy()?'':pick.value}
  if(!humans().length){openMotors();return null}
  const foe=$(id+'Rating').value
  cfg.maia=foe;put('cfg',cfg)
  return foe
 }
 read.show=show
 return read
}
function useMotor(id){
 const m=motorList.find(m=>m.id===id)
 if(m?.variante){cfg.casa=id;put('cfg',cfg);seen=new WeakMap();return}
 cfg.engine=m&&!m.principal?id:'';cfg.engineName=m?.nome||'';put('cfg',cfg)
 seen=new WeakMap()
}
async function openMotors(){
 let d
 try{d=await loadMotors()}catch(e){return modal('Motores','<p>'+esc(e.message)+'</p>')}
 if(d.tarefa.fase&&!task){task=d.tarefa;taskTimer=setTimeout(watchTask,300)}
 taskView=openMotors
 const using=m=>m.variante?m===casaMotor():cfg.engine?m.id===cfg.engine:m.principal,house=motorCatalog.filter(c=>c.variante&&!motorList.some(m=>m.id===c.id)),free=motorCatalog.filter(c=>!c.variante&&!(c.id==='maia'&&humans().length)&&!motorList.some(m=>m.id===c.id||m.nome===c.nome))
 modal('Motores','<div id="task" hidden></div><div class="bad" id="baseErr" role="alert"></div>'+
  '<h3>Neste computador</h3>'+(motorList.length?'<div class="bases motors">'+motorList.map((m,i)=>m.grupo?'':'<div><span><b>'+esc(m.nome)+'</b><small>'+(m.principal?'Motor padrão. Também joga contra você':{sistema:'Instalado no sistema',baixado:'Baixado pelo Seadevil · '+esc(m.licenca),indicado:'Indicado por você'}[m.origem])+(m.variante?' · só crazyhouse':'')+(motorCatalog.some(c=>c.id===m.id&&c.uma)?' · só a melhor linha':'')+(m.ajustes?' · '+m.ajustes+(m.ajustes>1?' ajustes seus':' ajuste seu'):'')+'</small></span>'+
   '<button data-tune="'+i+'" title="Ajustes de '+esc(m.nome)+'" aria-label="Ajustes de '+esc(m.nome)+'">'+icon('Settings2')+'</button><button data-use="'+i+'" aria-pressed="'+!!using(m)+'">'+(using(m)?m.variante?'Em uso no crazyhouse':'Analisando':m.variante?'Usar no crazyhouse':'Usar na análise')+'</button>'+
   (m.origem==='sistema'||m.principal?'':'<button data-drop="'+i+'" title="'+(m.origem==='baixado'?'Apagar ':'Tirar da lista: ')+esc(m.nome)+'" aria-label="'+(m.origem==='baixado'?'Apagar ':'Tirar da lista: ')+esc(m.nome)+'">'+icon('Trash2')+'</button>')+'</div>').join('')+(humans().length?'<div><span><b>Maia</b><small>Joga como gente, de 1100 a 1900. Escolha o nível ao começar uma partida</small></span><button id="playMaia">Jogar</button><button id="dropMaia" title="Apagar Maia" aria-label="Apagar Maia">'+icon('Trash2')+'</button></div>':'')+'</div>':'<p>Nenhum motor instalado. Baixe um abaixo para o Seadevil analisar com força total.</p>')+
  (motorList.length?'<button class="secondary" id="toDuel" data-i="Swords">Colocar dois motores para duelar</button><button class="secondary" id="toCup" data-i="Users">Torneio entre vários motores</button>':'')+
  (house.length?'<h3>Para crazyhouse</h3><div class="bases motors">'+house.map(c=>'<div><span><b>'+esc(c.nome)+'</b><small>'+esc(c.nota)+' '+bigSize(c.tamanho)+' · '+esc(c.licenca)+'</small></span><button data-get="'+c.id+'" data-job>Baixar</button></div>').join('')+'</div>':'')+
  (free.length?'<h3>Para baixar</h3><div class="bases motors">'+free.map(c=>'<div><span><b>'+esc(c.nome)+(c.forca?' <em>'+c.forca+'</em>':'')+'</b><small>'+esc(c.nota)+(c.uma?' Mostra só a melhor linha.':'')+' '+bigSize(c.tamanho)+' · '+esc(c.licenca)+'</small></span><button data-get="'+c.id+'" data-job>Baixar</button></div>').join('')+'</div><small>O número ao lado do nome é a força medida pela <a href="https://computerchess.org.uk/ccrl/404/" target="_blank" rel="noopener">CCRL</a> em partidas rápidas, em dezembro de 2026. Diferenças de até 20 pontos não querem dizer muito.</small>':'')+
  (tables.tamanho?'<h3>Tabelas de finais</h3><div class="bases motors"><div><span><b>Syzygy, até cinco peças</b><small>'+(tables.pronta?'Instaladas. Nesses finais o motor sabe o resultado exato.':'O motor passa a saber o resultado exato desses finais. Vale para todos os motores que aceitam a tabela.')+' '+bigSize(tables.tamanho)+'</small></span>'+(tables.pronta?'<button id="dropTables" title="Apagar tabelas" aria-label="Apagar tabelas">'+icon('Trash2')+'</button>':'<button id="getTables" data-job>Baixar</button>')+'</div></div>':'')+
  '<h3>Outro motor UCI</h3><form id="motorForm"><input id="motorPath" maxlength="500" placeholder="/caminho/do/motor" aria-label="Caminho do arquivo do motor" autocomplete="off" spellcheck="false"><button class="secondary" data-job>Adicionar</button></form>'+
  '<small>Os motores vêm da página oficial de cada autor. A Maia usa o programa da Leela compilado pelo Homebrew. O Seadevil confere o arquivo antes de abri-lo. Um motor é um programa: indique só arquivos em que você confia.</small>')
 drawTask()
 const body=$('dialogBody')
 for(const b of body.querySelectorAll('[data-use]'))b.onclick=()=>{useMotor(motorList[+b.dataset.use].id);think();openMotors()}
 for(const b of body.querySelectorAll('[data-get]'))b.onclick=()=>run('motor',{id:b.dataset.get})
 for(const b of body.querySelectorAll('[data-drop]'))b.onclick=async()=>{
  const m=motorList[+b.dataset.drop]
  if(!confirm(m.origem==='baixado'?'Apagar '+m.nome+' deste computador? Dá para baixar de novo.':'Tirar '+m.nome+' da lista? O arquivo continua no computador.'))return
  try{await ask('remover',{id:m.id});if(cfg.engine===m.id){useMotor('');think()}openMotors()}catch(e){fail(e,'baseErr')}
 }
 for(const b of body.querySelectorAll('[data-tune]'))b.onclick=()=>tuneMotor(motorList[+b.dataset.tune])
 if($('playMaia'))$('playMaia').onclick=()=>newGame(0,cfg.maia||'maia-1500')
 if($('dropMaia'))$('dropMaia').onclick=async()=>{
  if(!confirm('Apagar a Maia deste computador? Dá para baixar de novo.'))return
  try{await ask('remover',{id:'maia'});openMotors()}catch(e){fail(e,'baseErr')}
 }
 if($('getTables'))$('getTables').onclick=()=>run('tabelas',{})
 if($('dropTables'))$('dropTables').onclick=async()=>{
  if(!confirm('Apagar as tabelas de finais? Dá para baixar de novo.'))return
  try{await ask('apagar-tabelas');freshAnalysis();think();openMotors()}catch(e){fail(e,'baseErr')}
 }
 if($('toDuel'))$('toDuel').onclick=()=>newGame(3)
 if($('toCup'))$('toCup').onclick=()=>openCup()
 $('motorForm').onsubmit=async e=>{
  e.preventDefault();const caminho=$('motorPath').value.trim()
  if(!caminho)return $('motorPath').focus()
  $('baseErr').textContent=''
  try{const {nome}=await ask('indicar',{caminho});await openMotors();say(nome+' adicionado.')}catch(x){fail(x,'baseErr');$('modal').scrollTop=0}
 }
}
$('engineName').onclick=openMotors
// O que já foi calculado com os valores antigos não serve mais.
function freshAnalysis(){recentAnalysis.clear();seen=new WeakMap()}
const optionNames={threads:'Núcleos do processador',hash:'Memória, em MB',syzygypath:'Pasta das tabelas de finais',uci_limitstrength:'Limitar a força',uci_elo:'Força quando limitada, em Elo','move overhead':'Folga por lance, em ms',moveoverhead:'Folga por lance, em ms',
 evalfile:'Arquivo da rede neural',evalfilesmall:'Arquivo da rede neural pequena',contempt:'Evitar empate',ownbook:'Usar livro próprio',bookfile:'Arquivo do livro',syzygyprobedepth:'Profundidade mínima para consultar a tabela',syzygyprobelimit:'Máximo de peças na tabela',syzygy50moverule:'Regra dos 50 lances na tabela',
 temperature:'Variedade dos lances',uci_showwdl:'Informar chances de vitória'}
async function tuneMotor(m,back=openMotors){
 modal('Ajustes · '+m.nome,'<p>Perguntando ao motor…</p>')
 let d
 try{d=await ask('opcoes',{id:m.id})}catch(e){return modal('Ajustes · '+m.nome,'<p>'+esc(e.message)+'</p><button class="secondary" id="backMotors">'+(back===openMotors?'Voltar aos motores':'Voltar à partida')+'</button>'),void($('backMotors').onclick=()=>back())}
 // Primeiro as que têm explicação em português. As outras são para quem conhece o motor.
 const order=Object.keys(optionNames),rank=o=>{const i=order.indexOf(o.nome.toLowerCase());return i<0?99:i}
 const list=d.opcoes.sort((a,b)=>rank(a)-rank(b)),known=list.filter(o=>rank(o)<99),rest=list.filter(o=>rank(o)===99)
 const field=o=>{
  const i=list.indexOf(o),label=optionNames[o.nome.toLowerCase()],name=o.nome.toLowerCase()
  const range=o.tipo==='spin'?(o.min??'')+' a '+(o.max==null?'':count(o.max))+' · ':'',normal=o.tipo==='check'?o.padrao?'ligado':'desligado':String(o.padrao??'')
  const hint=name==='syzygypath'?d.tabelas?'Vazio usa as tabelas baixadas pelo Seadevil':'Vazio joga sem tabelas':range+'padrão '+(normal.length>40?normal.slice(0,40)+'…':normal||'vazio')
  const input=o.tipo==='check'?'<input type="checkbox" id="opt'+i+'"'+(o.valor?' checked':'')+'>':
   o.tipo==='combo'?'<select id="opt'+i+'">'+(o.var||[]).map(v=>'<option'+(v===o.valor?' selected':'')+'>'+esc(v)+'</option>').join('')+'</select>':
   o.tipo==='spin'?'<input type="number" id="opt'+i+'" value="'+(o.valor??'')+'"'+(o.min!=null?' min="'+o.min+'"':'')+(o.max!=null?' max="'+o.max+'"':'')+' step="1">':
   '<input id="opt'+i+'" value="'+esc(o.valor??'')+'" maxlength="500" autocomplete="off" spellcheck="false">'
  return '<label class="'+(o.tipo==='string'?'wide':'')+'"><span><b>'+esc(label||o.nome)+'</b><small>'+(label?esc(o.nome)+' · ':'')+esc(hint)+'</small></span>'+input+'</label>'
 }
 modal('Ajustes · '+d.nome,'<div class="bad" id="baseErr" role="alert"></div><form id="tuneForm" class="tune" novalidate>'+known.map(field).join('')+(rest.length?'<details'+(known.length?'':' open')+'><summary>Outras opções do motor ('+rest.length+')</summary><div class="tune">'+rest.map(field).join('')+'</div></details>':'')+'</form>'+
  '<small>O Seadevil testa o motor com os valores novos antes de guardar. O número de linhas e o nível do adversário são escolhidos nas telas de análise e de partida.</small>'+
  '<div class="pairButtons"><button class="secondary" id="backMotors">'+(back===openMotors?'Voltar aos motores':'Voltar à partida')+'</button><button class="secondary" id="resetTune">Restaurar padrões</button></div><button class="primary" id="saveTune">Aplicar</button>')
 $('backMotors').onclick=()=>back()
 const put=(o,v)=>{const el=$('opt'+list.indexOf(o));if(o.tipo==='check')el.checked=v;else el.value=v??''}
 $('resetTune').onclick=()=>{for(const o of list)put(o,o.padrao)}
 $('saveTune').onclick=async()=>{
  const ajustes={}
  for(const [i,o] of list.entries()){
   const el=$('opt'+i),v=o.tipo==='check'?el.checked:o.tipo==='spin'?el.value.trim()===''?o.padrao:Number(el.value):el.value
   if(o.tipo==='spin'&&(!Number.isInteger(v)||o.min!=null&&v<o.min||o.max!=null&&v>o.max)){
    el.closest('details')?.setAttribute('open','')
    $('baseErr').textContent=(optionNames[o.nome.toLowerCase()]||o.nome)+': use um número de '+o.min+' a '+o.max+'.'
    $('modal').scrollTop=0;el.focus();return
   }
   if(v!==o.padrao)ajustes[o.nome]=v
  }
  $('baseErr').textContent='';$('saveTune').disabled=true;$('saveTune').textContent='Testando o motor…'
  try{
   const {ajustes:n}=await ask('ajustar',{id:m.id,ajustes})
   freshAnalysis();think();await back();say(n?'Ajustes guardados.':'O motor usa os valores padrão.')
  }catch(e){if(!$('saveTune'))return;fail(e,'baseErr');$('modal').scrollTop=0;$('saveTune').disabled=false;$('saveTune').textContent='Aplicar'}
 }
 $('tuneForm').onsubmit=e=>{e.preventDefault();$('saveTune').click()}
}
// Campos de quem joga de brancas e de pretas no duelo.
function fillDuelists(chosen){
 for(const [id,c] of [['engW','w'],['engB','b']]){
  const el=$(id);if(!el)return
  const now=el.value||chosen?.[c]||''
  const crazy=setCasa??isCasa(base),fit=motorList.filter(m=>!!m.variante===crazy)
  el.innerHTML=(fit.length||crazy?fit:[{id:'',nome:nameOf(''),principal:true}]).map(m=>'<option value="'+(m.principal?'':m.id)+'">'+esc(m.nome)+'</option>').join('')
  el.value=now;if(el.selectedIndex<0)el.value=crazy?casaMotor()?.id||'':''
 }
}
function bindDuelists(chosen){
 $('duelists').hidden=!native
 if(!native||!dados)return
 fillDuelists(chosen)
 $('moreMotors').onclick=openMotors
 loadMotors().then(()=>fillDuelists(chosen)).catch(()=>{})
}
// Disputa: várias partidas entre dois motores. Cada abertura é jogada duas vezes, com as cores trocadas.
let series=null
const duelOpenings=['e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6','d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7','e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6','d4 Nf6 c4 g6 Nc3 Bg7 e4 d6','e4 e6 d4 d5 Nc3 Nf6','e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5',
 'd4 Nf6 c4 e6 Nc3 Bb4 e3 O-O','c4 e5 Nc3 Nf6 Nf3 Nc6','d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4','e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6','e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 g6','d4 f5 g3 Nf6 Bg2 e6','Nf3 d5 g3 Nf6 Bg2 c6','e4 d6 d4 Nf6 Nc3 g6']
const points=n=>(n%1?(n>1?Math.floor(n):'')+'½':String(n))
function startSeries(spec,games,fen){
 const first=Math.floor(Math.random()*duelOpenings.length)
 series={spec,games,fen,first,n:0,score:[0,0],pair:[spec.engines?.w||'',spec.engines?.b||'']}
 playSeries()
}
function playSeries(){
 const s=series,swap=s.n%2,[a,b]=s.pair,t=s.spec
 // Com a cor troca também o tempo, para cada motor ficar sempre com o seu.
 const spec=swap?{...t,engines:{w:b,b:a},w:t.b,b:t.w,winc:t.binc,binc:t.winc}:{...t,engines:{w:a,b}}
 setup(s.fen,s.fen===start||s.fen===casaStart?duelOpenings[(s.first+(s.n>>1))%duelOpenings.length].split(' '):[],{power:true,gameName:'Duelo entre motores',flip})
 s.n++;s.over=false;series=s
 path[0].headers={Event:'Duelo entre motores',Date:new Date().toLocaleDateString('sv').replaceAll('-','.'),Round:String(s.n)}
 startDuel(spec)
}
// Encerra a partida decidida, para a disputa andar. Vale o que os dois motores dizem, em lances seguidos.
function settle(){
 if(!series||ended)return ''
 const last=n=>at>=n?path.slice(at-n,at).map(p=>p.ev):[null]
 const six=last(6),long=last(16)
 // No crazyhouse a vantagem vai e volta: só uma muito maior decide.
 const sure=isCasa(base)?2500:1000
 if(six.every(v=>v!=null&&v>=sure))return '1-0'
 if(six.every(v=>v!=null&&v<=-sure))return '0-1'
 if(at>=80&&long.every(v=>v!=null&&Math.abs(v)<=8)||at>=400)return '1/2-1/2'
 return ''
}
function seriesOver(){
 const s=series,last=path.at(-1)
 if(!s||s.over)return
 s.over=true;clearClocks();pausedDuel=false
 const r=last.timeResult||(g.in_checkmate()?g.turn()==='w'?'0-1':'1-0':'1/2-1/2'),gain=r==='1-0'?[1,0]:r==='0-1'?[0,1]:[.5,.5]
 if((s.n-1)%2)gain.reverse()
 s.score[0]+=gain[0];s.score[1]+=gain[1]
 if(dados)ask('guardar',{pgn:pgn()}).then(loadBases).then(()=>{explored.clear();drawSources()}).catch(e=>say(e.message))
 if(s.n===s.games)s.done=true
 else{
  const next=()=>{
   if(series!==s||!s.over)return
   // Espera quem está com uma janela aberta ou revendo lances.
   if($('modal').open||view||at!==path.length-1)return void setTimeout(next,700)
   playSeries()
  }
  setTimeout(next,1800)
 }
 historyUI()
}
function seriesUI(){
 $('matchBar').hidden=!series
 if(!series)return
 const s=series,[a,b]=s.pair.map(nameOf)
 $('matchScore').innerHTML='<span>'+esc(a)+'</span> '+points(s.score[0])+' × '+points(s.score[1])+' <span>'+esc(b)+'</span>'
 $('matchInfo').textContent=s.done?'Disputa encerrada':'Partida '+s.n+' de '+s.games
 $('matchGames').hidden=!s.done||!dados
 $('matchEnd').textContent=s.done?'Fechar':'Encerrar disputa'
}
$('matchEnd').onclick=()=>{haltDuel(false);clearClocks();series=null;pausedDuel=false;go(at)}
$('matchGames').onclick=async()=>{await loadBases().catch(()=>{});const b=baseList.find(b=>b.id==='duelos');if(b)searchBase(b)}
