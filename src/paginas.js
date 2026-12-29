// Páginas inteiras: Início, Partidas, Treino e Estudos. O tabuleiro fica guardado por trás e volta como estava.
let view='',viewDraw=null,viewOld=false
const railOf={inicio:'start',parecer:'start',abertura:'start',partidas:'database',treino:'training',estudos:'library',torneio:'play'},pageIcons={inicio:'House',parecer:'ChartNoAxesCombined',abertura:'BookOpen',partidas:'Database',treino:'Target',estudos:'Library',torneio:'Swords',editor:'Pencil'}
function railUI(){
 const on=view?railOf[view]:trial?'analysis':ending||quiz?'training':mode==='training'?'training':mode==='play'?'play':'analysis'
 for(const id of ['start','analysis','play','training','database','library'])$(id).classList.toggle('active',id===on)
}
// redraw refaz a página depois de uma tarefa ou de uma janela.
function page(name,title,html,redraw,tools=''){
 const fresh=view!==name
 if($('modal').open)closeModal()
 if(fresh){
  if(duel)pauseDuel()
  else if(matchClock&&!ended&&!matchClock.paused){pauseClock();render()}
  stopAuto()
 }
 view=name;viewDraw=taskView=redraw
 if(!reviewing){running?.();running=null}
 $('desk').hidden=true
 $('pageIcon').innerHTML=pageIcons[name]?icon(pageIcons[name]):'';$('pageTitle').textContent=title;$('pageTools').innerHTML=tools;$('pageBody').innerHTML=html;$('page').hidden=false;$('page').className='at-'+name
 decorate();railUI()
 if(fresh){$('page').scrollTop=0;$('pageTitle').focus?.()}
 drawTask()
 return true
}
function hidePage(){
 if(!view)return
 view='';viewDraw=null;$('page').hidden=true;$('pageBody').innerHTML='';$('desk').hidden=false
 // Escondida, a notação perde a rolagem. Refazer a lista traz o lance atual de volta à vista.
 movesHTML=''
}
function closePage(){if(!view)return;hidePage();render();think()}
$('pageClose').onclick=closePage
// Uma janela aberta sobre a página usa os mesmos campos. Ao fechar, ela se esvazia e a página volta a valer.
$('modal').addEventListener('close',()=>{if(!$('modal').open&&view){$('dialogBody').innerHTML='';taskView=viewDraw;if(viewOld){viewOld=false;viewDraw()}}})
const busyLive=()=>{if(!liveOn())return false;say('Termine a partida antes.');return true}

// --- Números das partidas da pessoa ---
let myGames=null,myGamesOf=''
async function loadGames(){
 await loadBases()
 const b=myBase()
 if(!b){myGames=null;myGamesOf='';return null}
 const mark=b.id+'|'+b.total
 if(myGamesOf!==mark||!myGames){myGames=(await ask('diagnostico',{base:b.id})).partidas;myGamesOf=mark}
 return b
}
const pace={bullet:'Bullet',blitz:'Blitz',rapida:'Rápida',classica:'Clássica',correspondencia:'Correspondência'}
const phaseNames=[['Abertura','Meio-jogo','Final'],['Lances 1 a 10','11 a 25','26 em diante']],phaseText=[['A abertura','O meio-jogo','O final'],['Até o lance 10','Entre os lances 11 e 25','Do lance 26 em diante']]
// No crazyhouse as peças voltam ao tabuleiro e não há final: as partes são contadas em lances.
const crazyMine=()=>+!!myBase()?.variante
const family=s=>(s||'').split(' · ')[0]
const paceText=t=>t&&t!=='-'?t.replace(/^(\d+)/,s=>s%60?decimal(s/60):s/60):''
const share=(a,b)=>b?Math.round(a*100/b):0
const decimal=(v,n=1)=>comma(v.toFixed(n))
function tally(list){
 const over=list.filter(p=>p.ponto!=null),won=over.filter(p=>p.ponto===1),lost=over.filter(p=>p.ponto===0),rated=list.filter(p=>p.precisao!=null)
 const parts=[0,1,2].map(k=>rated.reduce((a,p)=>[a[0]+p.fases[k][0],a[1]+p.fases[k][1]],[0,0]))
 const rush=[0,1].map(k=>rated.reduce((a,p)=>p.apuro?[a[0]+p.apuro[k][0],a[1]+p.apuro[k][1]]:a,[0,0]))
 const score=l=>l.length?l.reduce((a,p)=>a+p.ponto,0)*100/l.length:0
 const groups=c=>{
  const m=new Map()
  for(const p of over)if(p.cor===c&&p.abertura){const f=family(p.abertura);m.has(f)?m.get(f).push(p):m.set(f,[p])}
  return [...m].map(([name,l])=>({name,n:l.length,score:score(l),w:l.filter(p=>p.ponto===1).length,d:l.filter(p=>p.ponto===.5).length,l:l.filter(p=>p.ponto===0).length})).sort((a,b)=>b.n-a.n)
 }
 return {n:over.length,won:won.length,lost:lost.length,score:score(over),rated,accuracy:rated.length?rated.reduce((a,p)=>a+p.precisao,0)/rated.length:null,parts,rush,
  flagged:lost.filter(p=>p.fim==='tempo').length,flags:won.filter(p=>p.fim==='tempo').length,by:{w:groups('w'),b:groups('b')},white:score(over.filter(p=>p.cor==='w')),black:score(over.filter(p=>p.cor==='b'))}
}
// O que mais pesa, do mais claro ao menos claro. Cada conselho mostra o número em que se apoia.
function advice(t){
 const out=[],rate=t.parts.map(([n,q])=>n>60?q/n:0),worst=rate.indexOf(Math.max(...rate)),all=t.parts.reduce((a,p)=>a+p[1],0)
 if(t.rated.length>=10&&rate[worst])out.push({size:3,text:phaseText[crazyMine()][worst]+' é onde você mais perde: '+decimal(rate[worst])+' pontos por lance, e '+share(t.parts[worst][1],all)+'% do total.',go:crazyMine()?['Treinar meus erros','errors']:[['Treinar o repertório','rep'],['Treinar tática','tactics'],['Treinar finais','endings']][worst]})
 if(t.lost>=15&&share(t.flagged,t.lost)>=20)out.push({size:share(t.flagged,t.lost)/12,text:share(t.flagged,t.lost)+'% das suas derrotas foram pelo relógio, '+t.flagged+' de '+t.lost+'. Um ritmo com acréscimo ajuda.',go:['Ver essas partidas','tempo']})
 const bad=['w','b'].flatMap(c=>t.by[c].filter(o=>o.n>=12).map(o=>({...o,c}))).sort((a,b)=>a.score-b.score)[0]
 if(bad&&bad.score<=t.score-6)out.push({size:(t.score-bad.score)/6,text:bad.name+(ingles?' as ':' de ')+cnl(bad.c)+' rende '+Math.round(bad.score)+'% em '+bad.n+' partidas. Sua média é '+Math.round(t.score)+'%.',go:['Ver essas partidas','opening',bad]})
 const [calm,rush]=t.rush.map(([n,q])=>n>40?q/n:0)
 if(calm&&rush>calm*1.3)out.push({size:rush/calm,text:'Com pouco tempo no relógio, cada lance custa '+decimal(rush/calm)+' vezes mais.',go:['Ver derrotas no tempo','tempo']})
 if(Math.abs(t.white-t.black)>=8&&t.n>=60)out.push({size:Math.abs(t.white-t.black)/8,text:'De '+cnl(t.white<t.black?'w':'b')+' você faz '+Math.round(Math.min(t.white,t.black))+'% dos pontos, contra '+Math.round(Math.max(t.white,t.black))+'% de '+cnl(t.white<t.black?'b':'w')+'.',go:crazyMine()?null:['Treinar o repertório','rep']})
 return out.sort((a,b)=>b.size-a.size).slice(0,3)
}
// Média móvel da precisão, da partida mais antiga à mais nova.
function trendLine(list){
 const all=list.slice().reverse(),span=Math.max(3,Math.min(12,Math.round(all.length/6)))
 return all.map((p,i)=>{const w=all.slice(Math.max(0,i-span+1),i+1);return {p,v:w.reduce((a,x)=>a+x.precisao,0)/w.length}}).slice(all.length>span*2?span-1:0)
}
function trendChart(list){
 const pts=trendLine(list);if(pts.length<5)return '<p class="soft">São precisas pelo menos cinco partidas avaliadas.</p>'
 const lo=Math.floor((Math.min(...pts.map(p=>p.v))-2)/5)*5,hi=Math.min(100,Math.ceil((Math.max(...pts.map(p=>p.v))+2)/5)*5)
 const x=i=>+(i*600/(pts.length-1)).toFixed(1),y=v=>+(130-(v-lo)*124/(hi-lo)).toFixed(1),ticks=[lo,(lo+hi)/2,hi]
 return '<div class="trend" id="trend" data-lo="'+lo+'" data-hi="'+hi+'"><div class="axis">'+ticks.slice().reverse().map(t=>'<span>'+Math.round(t)+'%</span>').join('')+'</div><div class="plot"><svg viewBox="0 0 600 134" preserveAspectRatio="none" role="img" aria-label="Precisão média, de '+Math.round(pts[0].v)+'% a '+Math.round(pts.at(-1).v)+'%">'+ticks.map(t=>'<path class="rule" d="M0 '+y(t)+'h600"/>').join('')+
  '<path class="curve" d="M'+pts.map((p,i)=>x(i)+' '+y(p.v)).join('L')+'"/></svg><i class="spot" hidden></i><output hidden></output></div></div><p class="soft ends"><span>'+dayOf(pts[0].p.data)+'</span><span>'+dayOf(pts.at(-1).p.data)+'</span></p>'
}
const dayOf=d=>(d||'').split('.').reverse().join('/')
function bindTrend(list){
 const box=$('trend');if(!box)return
 const pts=trendLine(list),plot=box.querySelector('.plot'),spot=plot.querySelector('.spot'),tip=plot.querySelector('output'),lo=+box.dataset.lo,hi=+box.dataset.hi
 plot.onpointermove=e=>{
  const r=plot.getBoundingClientRect(),i=Math.max(0,Math.min(pts.length-1,Math.round((e.clientX-r.left)/r.width*(pts.length-1)))),{p,v}=pts[i],left=i*100/(pts.length-1)
  spot.hidden=tip.hidden=false
  spot.style.left=left+'%';spot.style.top=(130-(v-lo)*124/(hi-lo))*100/134+'%'
  tip.textContent='Média '+Math.round(v)+'% · esta partida '+p.precisao+'% · '+dayOf(p.data);tip.style.left=Math.max(18,Math.min(82,left))+'%'
 }
 plot.onpointerleave=()=>{spot.hidden=tip.hidden=true}
}
const resultWord=p=>p.ponto==null?'Sem resultado':(p.ponto===1?'Vitória':p.ponto===0?'Derrota':'Empate')+(p.fim==='tempo'&&p.ponto!==.5?' no tempo':p.fim==='mate'?' por mate':'')
const resultTone=p=>p.ponto===1?'win':p.ponto===0?'lose':'tie'

// --- Início ---
let looking={pace:null,span:0}
async function openStart(){
 if(busyLive())return
 let b=null,wrong=''
 if(dados)try{b=await loadGames()}catch(e){wrong=e.message}
 const live=!!myGames?.length
 if(live&&looking.pace==null){
  const n={};for(const p of myGames)n[p.ritmo]=(n[p.ritmo]||0)+1
  looking.pace=Object.entries(n).sort((x,y)=>y[1]-x[1])[0][0]
 }
 page('inicio','Início','<div class="cards three" id="today"></div>'+
  (dados?'<section class="panel" id="activity" aria-label="Seu treino nos últimos meses"></section>':'')+
  (wrong?'<p class="bad">'+esc(wrong)+'</p>':'')+
  (live?'<section id="mirror"></section>':dados&&!wrong?'<section class="panel welcome"><h2>Veja onde você perde pontos</h2><p>Com as suas partidas no computador, o Seadevil mostra em que fase, abertura e ritmo você mais erra, e leva direto ao treino.</p><button class="primary" id="getGames" data-i="Download">Trazer minhas partidas</button></section>':''),openStart)
 if($('getGames'))$('getGames').onclick=()=>openBases()
 drawToday();if(live)drawMirror()
 drawActivity();if(dados)loadActivity().then(drawActivity).catch(()=>{})
 if(dados&&b)Promise.all([loadErrors().catch(()=>{}),loadStudy().catch(()=>{})]).then(()=>{if(view==='inicio')drawToday()})
}
function drawToday(){
 const p=myGames?.[0],due=errorList.length?dueToday(errorList).length:0,rep=repDue().length,rev=tactics?.rever||0
 const jobs=[due&&count(due)+(due>1?' erros seus':' erro seu'),rep&&count(rep)+(rep>1?' posições':' posição')+' do repertório',rev&&count(rev)+(rev>1?' táticas':' tática')+' para rever'].filter(Boolean)
 const still=path.length>1||!blank()
 $('today').innerHTML=(p?'<article class="panel card last"><small>'+icon('History')+'Última partida</small><h2><i class="pip '+resultTone(p)+'"></i>'+resultWord(p)+' contra '+esc(p.contra)+'</h2><p>'+esc([family(p.abertura),paceText(p.tempo),dayOf(p.data)].filter(Boolean).join(' · '))+(p.precisao!=null?'<br>Precisão de '+p.precisao+'%':'')+'</p><div class="row"><button class="primary" id="lastGuide" data-i="CircleHelp">Rever com perguntas</button><button class="secondary" id="lastOpen">Abrir</button></div></article>':'')+
  '<article class="panel card today"><small>'+icon('Target')+'Treino de hoje</small><h2>'+(jobs.length?jobs[0]:'Nada vencido hoje')+'</h2><p>'+(jobs.length>1?'E mais: '+jobs.slice(1).join(' e ')+'.':jobs.length?'Alguns minutos resolvem.':'Aproveite para fazer tática ou um final.')+'</p><div class="row"><button class="'+(p?'secondary':'primary')+'" id="todayGo" data-i="Target">'+(jobs.length?'Treinar':'Escolher um treino')+'</button></div></article>'+
  '<article class="panel card withBoard"><div><small>'+icon('ChartNoAxesCombined')+'No tabuleiro</small><h2>'+esc(still?gameName||(path[0].headers?.White?path[0].headers.White+' × '+(path[0].headers.Black||'?'):opening()[2]):'Tabuleiro novo')+'</h2><p>'+(still?'Lance '+Math.ceil(at/2)+' de '+Math.ceil((path.length-1)/2):'Pronto para analisar')+'</p><div class="row"><button class="secondary" id="todayBoard">'+(still?'Continuar':'Abrir')+'</button></div></div><div class="mini">'+miniBoard(new Chess(g.fen()),path[at].m,flip)+'</div></article>'
 decorate()
 if(p){const b=myBase();$('lastOpen').onclick=()=>openGame({base:b.id,id:p.id}).catch(e=>say(e.message));$('lastGuide').onclick=()=>guideGame({base:b.id,id:p.id})}
 $('todayGo').onclick=()=>due&&jobs.length?startDeck(dueToday(errorList)):rep?startRep():rev?startTactics('rever'):train()
 $('todayBoard').onclick=closePage
}
function drawMirror(){
 const kinds=[...new Set(myGames.map(p=>p.ritmo))].filter(k=>pace[k]&&(k===looking.pace||myGames.filter(p=>p.ritmo===k).length>=10)).sort((a,b)=>Object.keys(pace).indexOf(a)-Object.keys(pace).indexOf(b))
 let list=looking.pace?myGames.filter(p=>p.ritmo===looking.pace):myGames
 const whole=list.length;if(looking.span)list=list.slice(0,looking.span)
 const t=tally(list),tips=advice(t),lossAll=t.parts.reduce((a,p)=>a+p[1],0),rates=t.parts.map(([n,q])=>n?q/n:0),top=Math.max(...rates,.01)
 const chips=(name,items,now)=>'<div class="chips" role="group" aria-label="'+name+'">'+items.map(([v,s])=>'<button data-'+(name==='Ritmo'?'pace':'span')+'="'+v+'" aria-pressed="'+(v===now)+'">'+s+'</button>').join('')+'</div>'
 const table=c=>{const l=t.by[c].filter(o=>o.n>=3).slice(0,6);return '<div class="panel"><h3><i class="pawnDot '+c+'"></i>De '+cnl(c)+'</h3>'+(l.length?'<div class="openings">'+l.map(o=>'<button data-open="'+esc(o.name)+'" data-side="'+c+'" title="'+o.w+' vitórias, '+o.d+' empates, '+o.l+' derrotas"><b>'+esc(o.name)+'</b><span>'+o.n+'</span><em>'+Math.round(o.score)+'%</em><span class="bar"><i style="width:'+o.score+'%"></i></span></button>').join('')+'</div>':'<p class="soft">Ainda há poucas partidas.</p>')+'</div>'}
 $('mirror').innerHTML='<header class="mirrorHead"><h2>Seu jogo</h2>'+basePick('mirrorBase',myBase(),()=>{looking={pace:null,span:0};openStart()})+chips('Ritmo',[['','Todos'],...kinds.map(k=>[k,pace[k]])],looking.pace||'')+chips('Período',[[0,'Todas'],[200,'Últimas 200'],[50,'Últimas 50']].filter(([n])=>!n||n<whole),looking.span)+'<button class="secondary" id="toVerdict" data-i="ChartNoAxesCombined">Parecer completo</button></header>'+
  '<div class="tiles"><div><b>'+count(t.n)+'</b><small>partidas</small></div><div><b>'+Math.round(t.score)+'%</b><small>dos pontos possíveis</small></div><div><b>'+(t.accuracy==null?'—':Math.round(t.accuracy)+'%')+'</b><small>de precisão, em '+count(t.rated.length)+' avaliadas</small></div><div><b>'+share(t.flagged,t.lost)+'%</b><small>das derrotas no relógio</small></div></div>'+
  (tips.length?'<div class="panel tips"><h3>O que mais pesa</h3>'+tips.map((a,i)=>'<div><p>'+esc(a.text)+'</p>'+(a.go?'<button class="secondary" data-tip="'+i+'">'+a.go[0]+'</button>':'')+'</div>').join('')+'</div>':'')+
  '<div class="cards two"><div class="panel"><h3>Quanto cada lance custa, por fase</h3>'+(t.rated.length?'<div class="phaseBars">'+phaseNames[crazyMine()].map((name,k)=>'<div title="'+count(t.parts[k][0])+' lances seus"><span>'+name+'</span><span class="bar"><i style="width:'+rates[k]*100/top+'%"></i></span><b>'+decimal(rates[k])+'</b><small>'+share(t.parts[k][1],lossAll)+'% da perda</small></div>').join('')+'</div><p class="soft">Pontos de chance de vitória perdidos por lance, em média. Quanto menor, melhor.</p>':'<p class="soft">Nenhuma partida avaliada neste filtro. O Parecer completo passa o motor por elas.</p>')+'</div>'+
  '<div class="panel"><h3>Precisão ao longo do tempo</h3>'+trendChart(t.rated)+'</div></div>'+
  '<h3 class="loose">Aberturas mais jogadas e pontos feitos</h3><div class="cards two">'+table('w')+table('b')+'</div>'
 decorate();bindTrend(t.rated)
 $('toVerdict').onclick=()=>{Object.assign(judged,{ritmo:looking.pace||'',cor:'',meses:0});openVerdict()}
 for(const b of $('mirror').querySelectorAll('[data-pace]'))b.onclick=()=>{looking.pace=b.dataset.pace;drawMirror()}
 for(const b of $('mirror').querySelectorAll('[data-span]'))b.onclick=()=>{looking.span=+b.dataset.span;drawMirror()}
 const games=(filters,name='')=>searchBase(myBase(),false,{filters:[...(looking.pace?[looking.pace]:[]),...filters],opening:name})
 for(const b of $('mirror').querySelectorAll('[data-open]'))b.onclick=()=>games([b.dataset.side==='w'?'brancas':'pretas'],b.dataset.open)
 for(const b of $('mirror').querySelectorAll('[data-tip]'))b.onclick=()=>{
  const [,what,o]=tips[+b.dataset.tip].go
  if(what==='tempo')games(['tempo']);else if(what==='opening')games([o.c==='w'?'brancas':'pretas'],o.name);else train(what)
 }
}
$('start').onclick=()=>openStart()
