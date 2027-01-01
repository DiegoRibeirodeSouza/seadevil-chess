// Bases de partidas e conta do Lichess. Tudo passa pelo programa local, que só vai à internet quando o usuário pede.
const sources={masters:'Mestres · Lichess',lichess:'Jogadores · Lichess'}
const count=n=>n.toLocaleString(lingua),bigSize=n=>n>1e9?comma((n/1e9).toFixed(1))+' GB':Math.max(1,Math.round(n/1e6))+' MB'
let baseList=[],account=null
async function ask(acao,extra={}){
 if(!dados)throw Error('Abra o Seadevil pelo iniciador para usar as bases de partidas.')
 let r
 try{r=await fetch('/dados',{method:'POST',headers:{'Content-Type':'application/json','X-Gambito':dados},body:JSON.stringify({acao,...extra})})}
 catch{throw Error('O programa do Seadevil foi fechado. Abra-o de novo.')}
 if(!r.ok)throw Error('Atualize a página para continuar.')
 const d=await r.json()
 if(d.erro)throw Error(d.erro)
 return d
}
async function loadBases(){
 const d=await ask('inicio')
 baseList=d.bases;account=d.conta
 return d
}
// O que foi jogado na posição do tabuleiro.
const explored=new Map()
let exWait,exShown=''
// Uma posição de crazyhouse só existe nas bases da variante. O Lichess não tem partidas de mestres dela.
const sameKind=b=>!!b.variante===isCasa(base)
// Gente, a própria pessoa e máquinas não se misturam. O Fishtest só aparece quando escolhido pelo nome.
const inGroup={todas:b=>!b.grupo,minhas:b=>!!b.jogador,maquinas:b=>b.grupo&&b.fonte!=='fishtest'}
const groupBases=k=>baseList.filter(b=>sameKind(b)&&inGroup[k](b))
const exSource=()=>sources[cfg.source]&&!(isCasa(base)&&cfg.source==='masters')||(inGroup[cfg.source]?groupBases(cfg.source).length:baseList.some(b=>b.id===cfg.source&&sameKind(b)))?cfg.source:groupBases('todas').length||!groupBases('maquinas').length?'todas':'maquinas'
// O que jogam as pessoas de cada faixa. O Lichess separa as partidas pelo rating de quem joga.
const bands=[['','Todos os níveis'],['0,1000','Até 1199'],['1200,1400','1200 a 1599'],['1600,1800','1600 a 1999'],['2000,2200,2500','2000 ou mais']]
const bandSteps=[0,1000,1200,1400,1600,1800,2000,2200,2500]
function myBand(){
 const r=account?.ratings||[],mine=['Rápida','Clássica','Blitz','Bullet'].map(n=>r.find(x=>x[0]===n)).find(Boolean)
 return mine?String(bandSteps.findLast(s=>s<=mine[1])):''
}
const bandOf=()=>cfg.band==='meu'?myBand():bands.some(b=>b[0]===cfg.band)?cfg.band:''
function drawBands(){
 const mine=myBand(),i=bandSteps.indexOf(+mine),top=bandSteps[i+1]
 $('exLevel').hidden=exSource()!=='lichess'||!account
 $('exLevel').innerHTML=(mine?'<option value="meu">Meu nível: '+(i===0?'até 999':top?mine+' a '+(top-1):mine+' ou mais')+'</option>':'')+bands.map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('')
 $('exLevel').value=cfg.band==='meu'&&mine?'meu':bandOf()
}
let exKind=false
function explorerUI(){
 const free=!puzzle&&!drill&&!quiz&&!trial&&!duel&&mode==='analysis'&&!matchClock&&!locked,on=!!cfg.explorer&&free
 $('explore').disabled=!free;$('explore').setAttribute('aria-pressed',on);$('explorer').hidden=!on
 if(!on){clearTimeout(exWait);exShown='';return}
 if(exKind!==isCasa(base))drawSources()
 const fen=g.fen(),few=!isCasa(fen)&&fewPieces(fen)
 if(!few)askTable=false
 const source=few&&(askTable||sources[exSource()])?'finais':exSource(),key=source+(source==='lichess'?bandOf():'')+'|'+fen.split(' ').slice(0,4).join(' ')
 if(key===exShown)return
 clearTimeout(exWait);exShown=key;$('exAll').hidden=true
 if(explored.has(key))return drawExplorer(explored.get(key))
 // Quem passa depressa pelos lances não dispara uma consulta por lance.
 exWait=setTimeout(async()=>{
  let d
  try{d=await(source==='finais'?ask('finais',{fen}):ask('posicao',{base:source,fen,...(source==='lichess'&&bandOf()?{niveis:bandOf().split(',')}:{})}))}catch(e){d={erro:e.message}}
  if(!d.erro){if(explored.size>=300)explored.delete(explored.keys().next().value);explored.set(key,d)}
  if(exShown===key)drawExplorer(d)
 },sources[source]||source==='finais'?350:40)
}
function drawSources(){
 const s=exSource(),fit=baseList.filter(sameKind)
 exKind=isCasa(base)
 $('exSource').innerHTML=(fit.length?'<optgroup label="No computador">'+[['todas','Partidas de pessoas'+(exKind?' no crazyhouse':'')],['minhas','Só de jogadores que baixei'],['maquinas','Partidas de máquinas']].map(([k,t])=>{const n=groupBases(k).length;return n&&(k!=='minhas'||n<groupBases('todas').length)?'<option value="'+k+'">'+t+'</option>':''}).join('')+fit.map(b=>'<option value="'+b.id+'">'+esc(b.nome)+'</option>').join('')+'</optgroup>':'<option value="todas">Minhas bases</option>')+
  '<optgroup label="Pela internet">'+Object.entries(sources).filter(([k])=>!exKind||k!=='masters').map(([k,v])=>'<option value="'+k+'">'+v+(k==='lichess'&&!account?' (precisa entrar na conta)':'')+'</option>').join('')+'</optgroup>'
 $('exSource').value=s
 drawBands()
}
const resultText=r=>['1-0','½-½','0-1','*'][r]
function gameRow(p,i){
 return '<button data-game="'+i+'"><b>'+esc(p.brancas)+' × '+esc(p.pretas)+'</b><em>'+resultText(p.res)+'</em><small>'+esc([p.data.split('.').reverse().join('/'),p.elo||'',p.info].filter(Boolean).join(' · '))+'</small></button>'
}
function drawExplorer(d){
 const box=$('exBody'),online=!!sources[exSource()]
 if(d.categoria)return drawTable(d)
 $('exAll').hidden=online||!d.partidas?.length||!!inGroup[exSource()]&&groupBases(exSource()).length>1
 if(d.erro||!d.lances.length){
  const none=!online&&!baseList.some(sameKind)
  box.innerHTML='<div class="hint">'+esc(d.erro||(none?'Você ainda não tem bases de '+(isCasa(base)?'crazyhouse.':'partidas.'):!online&&at>=40?'As bases são consultadas até o lance 20.':'Nenhuma partida com esta posição.'))+'</div>'+(none?'<button class="secondary" id="getBases">Baixar partidas</button>':'')+(!d.erro&&!online&&!isCasa(base)&&fewPieces(g.fen())?'<button class="secondary" id="seeTable" title="A posição é enviada ao Lichess">Consultar a tabela de finais</button>':'')
  if($('seeTable'))$('seeTable').onclick=()=>{askTable=true;exShown='';explorerUI()}
  if(none)$('getBases').onclick=()=>openBases()
  return
 }
 const b=new Chess(g.fen()),all=d.lances.reduce((a,m)=>a+m.n,0),rows=[]
 for(const m of d.lances){
  // O Lichess escreve o roque como rei toma torre.
  const u=plainCastle(b,m.uci)
  const made=b.move(obj(u));if(!made)continue
  b.undo()
  const pc=x=>Math.round(x*100/m.n),part=(c,x)=>'<i class="'+c+'" style="flex:'+x+'">'+(pc(x)>14?pc(x)+'%':'')+'</i>'
  rows.push('<button data-play="'+u+'" title="Brancas '+pc(m.b)+'% · empate '+pc(m.e)+'% · pretas '+pc(m.p)+'%"><b>'+local(made.san)+'</b><span>'+Math.round(m.n*100/all)+'%</span><small>'+count(m.n)+'</small><span class="wdl">'+part('w',m.b)+part('d',m.e)+part('b',m.p)+'</span></button>')
 }
 // Nas partidas de máquinas o começo vem pronto do organizador.
 const book=at<16&&(exSource()==='maquinas'||baseList.find(b=>b.id===exSource())?.grupo)?'<small>Entre máquinas, os primeiros lances costumam ser impostos por quem organiza.</small>':''
 box.innerHTML='<div class="exMoves">'+rows.join('')+'</div>'+book+(d.partidas.length?'<div class="games">'+d.partidas.map(gameRow).join('')+'</div>':'')+(online?'<small>A posição que está no tabuleiro é enviada ao Lichess enquanto esta fonte estiver escolhida.</small>':'')
 box.scrollTop=0
 box.onclick=e=>{
  const m=e.target.closest('[data-play]'),p=e.target.closest('[data-game]')
  if(m)move(obj(m.dataset.play))
  else if(p)openGame(d.partidas[+p.dataset.game],g.fen()).catch(x=>say(x.message))
 }
}
$('explore').onclick=async()=>{
 cfg.explorer=!cfg.explorer;put('cfg',cfg);exShown=''
 if(cfg.explorer&&!baseList.length)await loadBases().catch(()=>{})
 drawSources();explorerUI()
}
$('exSource').onchange=()=>{cfg.source=$('exSource').value;put('cfg',cfg);drawBands();exShown='';explorerUI()}
$('exLevel').onchange=()=>{cfg.band=$('exLevel').value;put('cfg',cfg);exShown='';explorerUI()}
$('exAll').onclick=()=>searchBase(baseList.find(b=>b.id===exSource())||(inGroup[exSource()]?groupBases(exSource())[0]:0)||baseList.find(sameKind),true)
// Abre a partida na posição que estava no tabuleiro, se ela passar por ali.
let gameRequest=0
async function openGame(p,fen){
 const ticket=++gameRequest,here=path[at],page=view
 const d=await ask('abrir',{base:p.base,id:p.id})
 if(ticket!==gameRequest||here!==path[at]||page!==view||locked||liveOn()||trial||puzzle)throw Error('A abertura da partida foi cancelada.')
 series=null
 readGame(d.pgn)
 let place=0
 if(fen){
  const key=positionKey(new Chess(fen)),b=new Chess(base)
  for(let i=0;i<path.length;i++){if(i)b.move(obj(path[i].m));if(positionKey(b)===key){place=i;break}}
 }
 flip=!!d.jogador&&d.jogador.toLowerCase()===(path[0].headers.Black||'').toLowerCase()
 closeModal();go(place)
}
// Tela Partidas: conta, bases guardadas e o que dá para baixar.
let task=null,taskTimer=null,taskView=null
// Quem pediu a tarefa em silêncio recebe o resultado e decide o que dizer.
let hushed=null
function taskHTML(){
 if(!task?.fase)return ''
 const done=task.unidade?count(task.feito)+' de '+count(task.total)+' '+task.unidade:task.total?bigSize(task.feito)+' de '+bigSize(task.total):task.feito?count(task.feito)+' partidas':''
 return '<p role="status"><b>'+esc(task.fase)+'</b> '+done+(task.resta>5?' · faltam '+lasts(task.resta):'')+'</p><progress aria-label="Andamento"'+(task.total?' max="'+task.total+'" value="'+task.feito+'"':'')+'></progress><button id="stopTask">Cancelar</button>'
}
function drawTask(){
 const box=$('task');if(!box)return
 box.hidden=!task?.fase;box.innerHTML=taskHTML()
 if($('stopTask'))$('stopTask').onclick=async()=>{clearTimeout(taskTimer);task=null;hushed?.({});hushed=null;await ask('cancelar').catch(()=>{});drawTask();taskView()}
 for(const b of document.querySelectorAll('[data-job]'))b.disabled=!!task?.fase||b.dataset.job==='done'
}
async function watchTask(){
 clearTimeout(taskTimer)
 try{task=await ask('andamento')}catch(e){task={erro:e.message}}
 if(task.fase){drawTask();taskTimer=setTimeout(watchTask,500);return}
 const end=task,quiet=hushed,showing=!!($('modal').open?$('dialogBody'):$('pageBody')).querySelector('#task')
 task=null;myGamesOf='';if($('modal').open&&view&&!showing)viewOld=true
 if(end.fim){
  explored.clear();exShown='';await loadBases().catch(()=>{});drawSources();explorerUI()
  // Os estudos restaurados só aparecem numa página lida de novo.
  if(end.recarregar){put('aviso',end.aviso);location.reload();return}
  // Sem motor ao abrir, a página precisa recarregar para usar o que chegou.
  if(!bridge&&end.motor){remember();location.reload();return}
  if(!quiet)say(end.aviso||(end.repetidas&&end.novas?count(end.novas)+(end.novas>1?' partidas novas. ':' partida nova. ')+count(end.repetidas)+(end.repetidas>1?' repetidas ficaram de fora.':' repetida ficou de fora.'):end.repetidas?(end.repetidas>1?count(end.repetidas)+' partidas já estavam nas suas bases.':'A partida já estava nas suas bases.'):end.novas?count(end.novas)+(end.novas>1?' partidas novas prontas.':' partida nova pronta.'):'Nenhuma partida nova desde a última vez.'))
 }
 if(showing){await taskView(end);if(end.erro&&$('baseErr'))$('baseErr').textContent=end.erro}
 else if(end.erro&&!quiet)say(end.erro)
 if(quiet){hushed=null;quiet(end)}
}
async function run(acao,extra){
 $('baseErr').textContent=''
 try{await ask(acao,extra);task={fase:'Começando',feito:0,total:0};drawTask();$('modal').scrollTop=$('page').scrollTop=0;taskTimer=setTimeout(watchTask,300)}
 catch(e){fail(e,'baseErr')}
}
// Um arquivo grande vai inteiro para o programa, que trabalha nele em outro processo.
async function sendFile(f,copy=false){
 $('baseErr').textContent='';task={fase:'Copiando arquivo',feito:0,total:0};drawTask()
 try{
  const r=await fetch('/importar',{method:'POST',headers:{'X-Gambito':dados,'X-Nome':encodeURIComponent(f.name),...(copy?{'X-Copia':'1'}:{})},body:f}),x=await r.json()
  if(x.erro)throw Error(x.erro)
  watchTask()
 }catch(e){task=null;drawTask();fail(e,'baseErr')}
}
const shown={id:'',here:false,filters:[],opening:'',text:''}
const filterRows=[[['brancas','Brancas'],['pretas','Pretas']],[['vitorias','Vitórias'],['empates','Empates'],['derrotas','Derrotas']],[['rapida','Rápida'],['blitz','Blitz'],['bullet','Bullet'],['classica','Clássica']],[['graves','Erro grave']],[['tempo','No tempo']]]
function searchBase(b,here=false,{filters=[],opening='',text=''}={}){Object.assign(shown,{id:b.id,here,filters,opening,text});return openBases()}
const baseGroups=[['Partidas de jogadores',b=>b.jogador],['Outras bases',b=>!b.jogador&&!b.grupo],['Partidas de máquinas',b=>b.grupo]]
const baseRow=(x,i,on)=>'<div><button data-base="'+i+'" aria-pressed="'+on+'"><b>'+esc(x.nome)+'</b><small>'+count(x.total)+(x.total===1?' partida · ':' partidas · ')+bigSize(x.tamanho)+(x.licenca?' · '+esc(x.licenca):'')+(x.site&&x.site!=='Lichess'?' · '+esc(x.site):'')+'</small></button>'+(x.jogador&&/^(Lichess|Chess\.com)$/.test(x.site)?'<button data-sync="'+i+'" data-job title="Buscar partidas novas" aria-label="Buscar partidas novas de '+esc(x.nome)+'">'+icon('RefreshCw')+'</button>':'')+'<button data-drop="'+i+'" title="Excluir '+esc(x.nome)+'" aria-label="Excluir '+esc(x.nome)+'">'+icon('Trash2')+'</button></div>'
async function openBases(){
 if(busyLive())return
 let d
 try{d=await loadBases()}catch(e){return page('partidas','Partidas','<div class="panel"><p>'+esc(e.message)+'</p><small>O modo de abrir o arquivo direto no navegador não guarda bases nem acessa contas.</small></div>',openBases)}
 drawSources()
 if(d.tarefa.fase&&!task){task=d.tarefa;taskTimer=setTimeout(watchTask,300)}
 const mine=account&&ownBases().filter(b=>b.site==='Lichess'&&b.jogador.toLowerCase()===account.nome.toLowerCase()),b=baseList.find(b=>b.id===shown.id)||myBase()||baseList[0]
 if(b&&b.id!==shown.id)Object.assign(shown,{id:b.id,filters:[],opening:'',text:'',here:false})
 page('partidas','Partidas','<div id="task" hidden></div><div class="bad" id="baseErr" role="alert"></div><div class="split"><section id="games">'+(b?
   '<div class="searchRow"><input type="search" id="find" value="'+esc(shown.text)+'" placeholder="Jogador, torneio, abertura, ano" aria-label="Procurar em '+esc(b.nome)+'"><label class="keep"'+(sameKind(b)?'':' hidden')+'><input type="checkbox" id="onlyHere"'+(shown.here&&sameKind(b)?' checked':'')+'><span>Só com a posição do tabuleiro</span></label></div>'+
   (b.jogador?'<div class="filters">'+filterRows.map((r,i)=>'<div class="chips">'+r.map(([k,s])=>'<button data-filter="'+k+'" data-row="'+i+'" aria-pressed="'+shown.filters.includes(k)+'">'+s+'</button>').join('')+'</div>').join('')+(shown.opening?'<div class="chips"><button id="noOpening" aria-pressed="true" title="Tirar este filtro">'+esc(shown.opening.split('|')[0])+icon('X')+'</button></div>':'')+'</div>':'')+
   '<small id="foundCount" role="status"></small><div id="found" class="games'+(b.jogador?' mine':'')+'"></div>':
   '<div class="panel"><h2>Nenhuma partida no computador</h2><p>Entre na sua conta do Lichess, digite seu nome no Chess.com ou escolha outra fonte ao lado. Depois de baixadas, as partidas funcionam sem internet.</p></div>')+'</section><div class="sideCol">'+
  (b?'<div id="peek" class="panel"><div class="mini"></div><p><b>&nbsp;</b><small>&nbsp;</small></p></div>':'')+
  '<section class="panel account">'+(account?
   '<div><b>'+esc(account.nome)+'</b><small>'+(esc(account.ratings.map(r=>r.join(' ')).join(' · '))||'Conta Lichess conectada')+'</small></div><button class="primary" id="syncMine" data-job>'+(mine.length?'Buscar partidas novas':'Baixar todas as minhas partidas')+'</button>'+(mine.length&&!mine.every(b=>b.completa)?'<button class="secondary" id="syncAll" data-job>Completar com as antigas</button>':'')+'<button id="logout">Sair</button>':
   '<div><b>Conta Lichess</b><small>Você entra no site do Lichess. O Seadevil não vê a senha e não pede permissão para mexer na conta.</small></div><button class="primary" id="login" data-i="Lichess">Entrar com Lichess</button>')+'</section>'+
  baseGroups.map(([title,own])=>{const list=baseList.map((x,i)=>own(x)?baseRow(x,i,x===b):'').join('');return list&&'<section class="panel"><h3>'+title+'</h3><div class="bases">'+list+'</div></section>'}).join('')+
  '<section class="panel more"><details'+(b?'':' open')+'><summary>Partidas de um jogador</summary><form id="playerForm">'+options('playerSite','Site',['Lichess','Chess.com'],cfg.site==='Chess.com'?1:0)+'<input id="player" maxlength="31" placeholder="Nome de usuário" aria-label="Nome de usuário" autocomplete="off" spellcheck="false">'+options('howMany','Quantas, das mais novas às antigas',['200','1.000','Todas'],2)+'<button class="secondary" data-job>Baixar partidas</button><small>Vêm o xadrez comum e o crazyhouse, cada um na sua base. As partidas dos dois sites são públicas e não pedem senha. O Lichess entrega umas 25 por segundo. Se parar no meio, o que chegou fica guardado e dá para continuar depois.</small></form></details>'+
  '<details'+(b?'':' open')+'><summary>Torneios de mestres, mês a mês</summary><div id="catalog"><button class="secondary" id="showCatalog">Ver meses disponíveis</button></div></details>'+
  '<details id="masterBox"><summary>Grandes mestres e aberturas</summary><div id="masters"><button class="secondary" id="showMasters">Ver jogadores e aberturas</button></div></details>'+
  '<details id="machineBox"'+(b?'':' open')+'><summary>Partidas entre máquinas</summary><div id="machines"></div></details>'+
  '<details><summary>Arquivo do computador</summary><label>PGN de qualquer tamanho, também .zst, .gz, .zip, .7z ou .rar<input type="file" id="baseFile" data-job accept=".pgn,.zst,.gz,.zip,.7z,.rar"></label></details></section></div></div>',openBases)
 const body=$('pageBody')
 if(account){
  $('syncMine').onclick=()=>run('jogador',{nome:account.nome,quanto:mine.length?'novas':'todas'})
  if($('syncAll'))$('syncAll').onclick=()=>run('jogador',{nome:account.nome,quanto:'todas'})
  $('logout').onclick=async()=>{const r=await ask('sair').catch(()=>({}));say(r.avisado?'Você saiu da conta Lichess.':'Saiu aqui, mas o Lichess não respondeu. Confira em lichess.org, Preferências, Segurança.');openBases()}
 }else $('login').onclick=async()=>{try{const {url}=await ask('entrar');remember();location.href=url}catch(e){fail(e,'baseErr')}}
 $('playerForm').onsubmit=e=>{e.preventDefault();const nome=$('player').value.trim();cfg.site=['Lichess','Chess.com'][+$('playerSite').value];put('cfg',cfg);if(nome)run('jogador',{site:cfg.site,nome,quanto:['200','1000','todas'][+$('howMany').value]});else $('player').focus()}
 $('showCatalog').onclick=showCatalog;$('showMasters').onclick=showMasters;showMachines()
 if(masterList){$('masterBox').open=true;showMasters()}
 $('baseFile').onchange=()=>{const f=$('baseFile').files[0];if(f)sendFile(f)}
 for(const x of body.querySelectorAll('[data-base]'))x.onclick=()=>searchBase(baseList[+x.dataset.base])
 for(const x of body.querySelectorAll('[data-sync]'))x.onclick=()=>{const b=baseList[+x.dataset.sync];run('jogador',{site:b.site,nome:b.jogador,quanto:'novas'})}
 for(const x of body.querySelectorAll('[data-drop]'))x.onclick=async()=>{
  const old=baseList[+x.dataset.drop]
  if(!confirm('Excluir a base "'+old.nome+'"? Libera '+bigSize(old.tamanho)+' no disco. Seus estudos não mudam.'+(old.grupo?' Ela pode ser baixada de novo.':'')))return
  try{await ask('excluir',{base:old.id});explored.clear();exShown='';openBases()}catch(e){fail(e,'baseErr')}
 }
 if(b)gameList(b)
}
function myRow(p,i){
 return '<div><button data-game="'+i+'"><i class="pip '+resultTone(p)+'" title="'+resultWord(p)+'"></i><span><b>'+esc((p.cor==='w'?p.pretas:p.brancas))+'</b><small>'+(p.rival||'')+'</small></span><span><i class="pawnDot '+p.cor+'" title="De '+cnl(p.cor)+'"></i>'+esc(p.abertura||'Sem abertura')+'</span><em title="Precisão">'+(p.precisao==null?'':p.precisao+'%')+'</em><small>'+esc(paceText(p.tempo))+'</small><small>'+dayOf(p.data)+'</small></button><button data-guide="'+i+'" title="Rever com perguntas" aria-label="Rever com perguntas a partida contra '+esc(p.cor==='w'?p.pretas:p.brancas)+'">'+icon('CircleHelp')+'</button></div>'
}
// A lista de partidas, com busca, filtros e a posição final de quem está sob o ponteiro.
function gameList(b){
 const fen=g.fen(),box=$('found'),total=$('foundCount'),find=$('find'),here=$('onlyHere'),peek=$('peek'),boards=new Map()
 let list=[],wait,turn=0,look,looked=''
 const alive=()=>$('pageBody').contains(box)
 const load=async more=>{
  // Uma busca atrasada não escreve na página que veio depois.
  if(!alive())return
  const mine=++turn
  Object.assign(shown,{text:find.value,here:here.checked})
  try{
   const d=await ask('procurar',{base:b.id,busca:find.value,fen:here.checked?fen:null,pular:more?list.length:0,filtros:shown.filters,abertura:shown.opening})
   if(mine!==turn||!alive())return
   list=more?[...list,...d.partidas]:d.partidas
   box.innerHTML=list.map((p,i)=>p.cor?myRow(p,i):gameRow(p,i)).join('')+(list.length<d.total?'<button id="moreGames">Mostrar mais</button>':'')
   if(b.contagem&&!d.total){total.textContent='Esta base guarda só a contagem dos lances. Use o explorador, no tabuleiro.';peek.hidden=true;return}
   total.textContent=d.total?count(d.total)+(d.total>1?' partidas encontradas.':' partida encontrada.'):'Nenhuma partida encontrada.'
   if($('moreGames'))$('moreGames').onclick=e=>{e.stopPropagation();load(true)}
   if(!more&&list.length)preview(list[0])
   if(!list.length)peek.hidden=true
  }catch(e){if(alive())total.textContent=e.message}
 }
 async function preview(p){
  const key=looked=String(p.id)
  try{
   if(!boards.has(key))boards.set(key,await ask('abrir',{base:p.base,id:p.id}).then(d=>{
    const s=parseStudy(d.pgn);s.flip=p.cor?p.cor==='b':false
    return '<div class="mini">'+studyBoard(s)+'</div><p><b>'+esc(p.brancas)+' × '+esc(p.pretas)+'</b><small>Posição final · '+resultText(p.res)+' · '+Math.ceil(s.choices.length/2)+' lances</small></p>'
   }))
   if(looked===key&&alive()){peek.innerHTML=boards.get(key);peek.hidden=false}
  }catch{}
 }
 const point=e=>{const p=e.target.closest('[data-game],[data-guide]');if(!p)return;clearTimeout(look);look=setTimeout(()=>preview(list[+(p.dataset.game??p.dataset.guide)]),90)}
 box.onpointerover=point;box.addEventListener('focusin',point)
 box.onclick=e=>{
  const p=e.target.closest('[data-game]'),q=e.target.closest('[data-guide]')
  if(q)guideGame({base:b.id,id:list[+q.dataset.guide].id})
  else if(p)openGame(list[+p.dataset.game],here.checked?fen:null).catch(x=>{total.textContent=x.message})
 }
 find.oninput=()=>{clearTimeout(wait);wait=setTimeout(load,120)}
 here.onchange=()=>load()
 for(const c of $('pageBody').querySelectorAll('[data-filter]'))c.onclick=()=>{
  const k=c.dataset.filter,on=shown.filters.includes(k),row=filterRows[+c.dataset.row].map(x=>x[0])
  shown.filters=[...shown.filters.filter(f=>!row.includes(f)),...(on?[]:[k])]
  for(const x of $('pageBody').querySelectorAll('[data-filter]'))x.setAttribute('aria-pressed',shown.filters.includes(x.dataset.filter))
  load()
 }
 if($('noOpening'))$('noOpening').onclick=()=>{shown.opening='';openBases()}
 load()
}
async function showCatalog(){
 const box=$('catalog');box.innerHTML='<p>Consultando o Lichess…</p>'
 try{
  const {meses}=await ask('catalogo'),name=m=>new Date(m+'-15').toLocaleDateString(lingua,{month:'long',year:'numeric'})
  const show=n=>{
   box.innerHTML='<div class="bases">'+meses.slice(0,n).map(m=>'<div><span><b>'+name(m.mes)+'</b><small>'+count(m.total)+' partidas</small></span><button data-month="'+m.mes+'" data-job="'+(m.tenho?'done':'')+'">'+(m.tenho?'Baixado':'Baixar')+'</button></div>').join('')+'</div>'+(n<meses.length?'<button id="moreMonths">Meses anteriores</button>':'')+
    '<small>Partidas de torneios transmitidos pelo Lichess, licença CC BY-SA 4.0. Cada mês tem de 10 a 40 MB para baixar e ocupa cerca de quatro vezes isso no disco.</small>'
   if($('moreMonths'))$('moreMonths').onclick=()=>show(n+24)
   for(const b of box.querySelectorAll('[data-month]'))b.onclick=()=>run('baixar',{mes:b.dataset.month})
   drawTask()
  }
  show(6)
 }catch(e){box.innerHTML='<div class="bad">'+esc(e.message)+'</div><button class="secondary" id="showCatalog">Tentar de novo</button>';if($('showCatalog'))$('showCatalog').onclick=showCatalog}
}
$('database').onclick=()=>openBases()
// Primeira carga e volta da página de autorização do Lichess.
if(dados){
 const back=new URLSearchParams(location.search).get('conta')
 if(back)history.replaceState(null,'','/')
 setTimeout(()=>{
  if(back&&get('volta','')==='jogar'){
   put('volta','')
   openLobby().then(()=>{if(back==='ok')say('Pronto para jogar.');else if($('lobbyErr'))$('lobbyErr').textContent=back==='recusado'?'A autorização foi recusada no Lichess.':'Não foi possível concluir a autorização. Tente de novo.'})
  }else if(back)openBases().then(()=>{if(back==='ok')say('Conta Lichess conectada.');else $('baseErr').textContent=back==='recusado'?'A autorização foi recusada no Lichess.':'Não foi possível concluir a entrada. Tente de novo.'})
  else if(cfg.explorer)loadBases().then(()=>{drawSources();exShown='';explorerUI()}).catch(()=>{})
 },0)
}
