// --- Estatísticas: os números de todas as partidas ---
let stats={tab:'resumo',pace:null,months:0,side:'',men:1,heat:'pousos',mapSide:'w',sort:'n',deep:false,all:false},statSum=null,statTicket=0
const statSpans=[[0,'Tudo'],[12,'12 meses'],[6,'6 meses'],[3,'3 meses']]
const statTabs=[['resumo','Resumo'],['raiox','Raio-x'],['lances','Lances'],['aberturas','Aberturas'],['habitos','Hábitos']]
const statKinds=[['livro','book','Livro'],['brilhante','bril','Brilhante'],['excelente','fine','Excelente'],['bom','good','Bom'],['imprecisao','mild','Imprecisão'],['erro','warn','Erro'],['grave','bad','Erro grave']]
const statMen=['Peão','Cavalo','Bispo','Torre','Dama','Rei'],statPlural=['dos peões','dos cavalos','dos bispos','das torres','da dama','do rei']
const statDay=d=>{const [y,m,k]=d.split('.').map(Number);return Date.UTC(y,(m||1)-1,k||1)/864e5}
// O índice é a fórmula da precisão aplicada à perda média por lance.
const phaseIndex=([n,q])=>n?moveAccuracy(q/n):null
// O que o sistema de rating espera de cada partida, de 0 a 1.
const expected=l=>{const k=l.filter(p=>p.meu&&p.rival&&p.ponto!=null);return k.length?k.reduce((a,p)=>a+1/(1+10**((p.rival-p.meu)/400)),0)*100/k.length:null}
const scoreOf=l=>{const k=l.filter(p=>p.ponto!=null);return k.length?k.reduce((a,p)=>a+p.ponto,0)*100/k.length:0}
$('statsRail').onclick=()=>openStats()
async function openStats(){
 if(busyLive())return
 let b=null,wrong=''
 if(dados)try{b=await loadGames()}catch(e){wrong=e.message}
 if(b&&stats.pace==null){const n={};for(const p of myGames)n[p.ritmo]=(n[p.ritmo]||0)+1;stats.pace=Object.entries(n).sort((x,y)=>y[1]-x[1])[0]?.[0]||''}
 page('estatisticas','Estatísticas',wrong?'<p class="bad">'+esc(wrong)+'</p>':b?'<div id="statHead"></div><div id="statTabs"></div><div id="statBody"></div>':'<section class="panel welcome"><h2>Os números do seu xadrez</h2><p>Com as suas partidas no computador, esta página mostra o rating, as aberturas, os lances e o caminho das peças.</p><button class="primary" id="statGet" data-i="Download">Trazer minhas partidas</button></section>',openStats,
  '<button class="secondary" id="toDiary" data-i="NotebookPen">Diário</button><button class="secondary" id="statStart" data-i="ChevronLeft">Início</button>')
 $('statStart').onclick=()=>openStart();$('toDiary').onclick=()=>openDiary()
 if($('statGet'))$('statGet').onclick=()=>openBases()
 if(b)drawStats()
}
function statGames(){
 const d=new Date();d.setDate(d.getDate()-Math.round(30.4*stats.months))
 const from=stats.months?d.getFullYear()+'.'+String(d.getMonth()+1).padStart(2,'0')+'.'+String(d.getDate()).padStart(2,'0'):''
 return myGames.filter(p=>(!stats.pace||p.ritmo===stats.pace)&&(p.data||'')>=from)
}
const statChips=(key,name,items,now)=>'<div class="chips" role="group" aria-label="'+name+'">'+items.map(([v,s])=>'<button data-k="'+key+'" data-v="'+v+'" aria-pressed="'+(String(v)===String(now))+'">'+s+'</button>').join('')+'</div>'
function bindChips(box,done){for(const x of box.querySelectorAll('[data-k]'))x.onclick=()=>{const {k,v}=x.dataset;stats[k]=typeof stats[k]==='number'?+v:v;done(k);box.isConnected&&box.querySelector('[data-k="'+k+'"][data-v="'+v+'"]')?.focus()}}
function drawStats(){
 const kinds=Object.keys(pace).filter(k=>myGames.some(p=>p.ritmo===k)),list=statGames(),head=$('statHead'),b=myBase()
 head.innerHTML='<header class="mirrorHead">'+basePick('statBase',b,()=>{stats.pace=null;statSum=null;openStats()})+statChips('pace','Ritmo',[['','Todos'],...kinds.map(k=>[k,pace[k]])],stats.pace)+statChips('months','Período',statSpans,stats.months)+'</header>'
 bindChips(head,drawStats)
 $('statTabs').innerHTML='<div class="tabs" role="group" aria-label="Parte das estatísticas">'+statTabs.map(([v,n])=>'<button data-k="tab" data-v="'+v+'" aria-pressed="'+(v===stats.tab)+'">'+n+'</button>').join('')+'</div>'
 bindChips($('statTabs'),()=>{$('page').scrollTop=0;drawStats()})
 const mine=++statTicket
 if(!list.length){$('statBody').innerHTML='<p class="soft">Nenhuma partida neste ritmo e período.</p>';return}
 const panel=(...ids)=>ids.map(x=>'<section class="panel" id="'+x+'"></section>').join(''),two=(...ids)=>'<div class="cards two">'+panel(...ids)+'</div>'
 $('statBody').innerHTML={
  resumo:()=>panel('statSigns','statPies','statRating','statPhases','statMonths'),
  raiox:()=>panel('statVerdict')+two('statLead','statHold')+two('statPunish','statChain')+panel('statOnly'),
  lances:()=>two('statMoves','statMap')+panel('statMachine')+two('statClock','statThink')+two('statStyle','statEnds')+two('statCastle','statSides')+two('statQueens','statFinals'),
  aberturas:()=>panel('statOpenings','statVariety','statAlbum'),
  habitos:()=>two('statHour','statDay')+two('statOrder','statAfter')+two('statRival')}[stats.tab]()
 if(stats.tab==='resumo'){drawRating(list);drawPhases(list.filter(p=>p.precisao!=null),list);drawMonths(list)}
 if(stats.tab==='aberturas'){drawOpenings(list);drawVariety(list);drawAlbum();return}
 const key=[b.id,stats.pace,stats.months].join(),show=()=>({resumo:()=>{drawSigns();drawPies(list)},raiox:()=>drawDeep(b),lances:drawPlay,habitos:drawHabits})[stats.tab]()
 if(statSum?.key===key)return show()
 const first=$('statBody').querySelector(stats.tab==='resumo'?'#statSigns':'.panel');first.innerHTML='<p class="soft" role="status">Contando os lances de '+count(list.length)+' partidas…</p>'
 ask('estatisticas',{base:b.id,ritmo:stats.pace,meses:stats.months}).then(d=>{if(mine!==statTicket||view!=='estatisticas')return;statSum={...d,key};show()}).catch(e=>{if(mine===statTicket&&first.isConnected)first.innerHTML='<p class="bad">'+esc(e.message)+'</p>'})
}

// --- Gráfico de linhas no tempo ---
function timeChart(id,series,step,unit=''){
 const all=series.flatMap(s=>s.pts),lo=Math.floor((Math.min(...all.map(p=>p.v))-step*.15)/step)*step,hi=Math.ceil((Math.max(...all.map(p=>p.v))+step*.15)/step)*step
 const a=Math.min(...all.map(p=>p.x)),z=Math.max(a+1,...all.map(p=>p.x)),X=x=>+((x-a)*600/(z-a)).toFixed(2),Y=v=>+(194-(v-lo)*188/(hi-lo)).toFixed(2)
 let gap=step;while((hi-lo)/gap>5)gap*=2
 const ticks=[];for(let t=hi;t>=lo;t-=gap)ticks.push(t)
 // Os nomes ficam no fim das linhas, afastados quando elas terminam perto.
 const ends=series.map(s=>({s,y:Y(s.pts.at(-1).v)})).sort((p,q)=>p.y-q.y)
 for(let i=1;i<ends.length;i++)ends[i].y=Math.max(ends[i].y,ends[i-1].y+19)
 for(let i=ends.length-1,top=194;i>=0;i--,top-=19)ends[i].y=Math.min(ends[i].y,top)
 const when=x=>new Date(x*864e5).toLocaleDateString(lingua,{timeZone:'UTC',month:'short',year:'numeric'})
 setTimeout(()=>bindTime(id,series,{a,z,X,Y,unit}))
 return '<div class="lines" id="'+id+'"><div class="plot"><svg viewBox="0 0 600 200" preserveAspectRatio="none" role="img" aria-label="'+esc(series.map(s=>s.name+': de '+Math.round(s.pts[0].v)+' a '+Math.round(s.pts.at(-1).v)).join('. '))+'">'+ticks.map(t=>'<path class="rule" d="M0 '+Y(t)+'H600"/>').join('')+series.map(s=>'<path class="curve '+s.hue+'" d="M'+s.pts.map(p=>X(p.x)+' '+Y(p.v)).join('L')+'"/>').join('')+'</svg>'+
  ticks.map(t=>'<span class="tick" style="top:'+Y(t)/2+'%">'+count(t)+unit+'</span>').join('')+'<i class="probe" hidden></i>'+series.map(s=>'<i class="spot '+s.hue+'" hidden></i>').join('')+'<output hidden></output></div>'+
  '<div class="ends">'+ends.map(e=>'<span style="top:'+e.y/2+'%"><i class="'+e.s.hue+'"></i>'+esc(e.s.name)+'</span>').join('')+'</div><p class="soft"><span>'+when(a)+'</span><span>'+when(z)+'</span></p></div>'
}
function bindTime(id,series,{a,z,X,Y,unit}){
 const box=$(id);if(!box)return
 const plot=box.querySelector('.plot'),spots=[...plot.querySelectorAll('.spot')],tip=plot.querySelector('output'),probe=plot.querySelector('.probe')
 const hide=()=>{for(const x of [...spots,tip,probe])x.hidden=true}
 plot.onpointermove=e=>{
  const r=plot.getBoundingClientRect(),x=a+(e.clientX-r.left)/r.width*(z-a),near=series.map(s=>s.pts.reduce((m,p)=>Math.abs(p.x-x)<=Math.abs(m.x-x)?p:m)),at0=near[0],left=X(at0.x)/6
  probe.hidden=tip.hidden=false;probe.style.left=left+'%'
  series.forEach((s,i)=>{spots[i].hidden=false;spots[i].style.left=X(near[i].x)/6+'%';spots[i].style.top=Y(near[i].v)/2+'%'})
  tip.innerHTML='<b>'+new Date(at0.x*864e5).toLocaleDateString(lingua,{timeZone:'UTC'})+'</b>'+series.map((s,i)=>'<span><i class="'+s.hue+'"></i>'+esc(s.name)+' <b>'+count(Math.round(near[i].v))+unit+'</b></span>').join('')
  tip.style.left=Math.max(14,Math.min(86,left))+'%'
 }
 plot.onpointerleave=hide
}
// Média das últimas partidas, para a linha não pular a cada uma.
const rolling=(l,span,f)=>l.map((p,i)=>({x:statDay(p.data),v:f(l.slice(Math.max(0,i-span+1),i+1))})).filter(p=>p.v!=null)

function drawRating(list){
 const kinds=[...new Set(list.map(p=>p.ritmo))].map(k=>[k,list.filter(p=>p.ritmo===k&&p.meu)]).sort((a,b)=>b[1].length-a[1].length),[kind,own]=kinds[0],l=own.slice().reverse(),box=$('statRating')
 const title='<h2>Rating ao longo do tempo'+(pace[kind]?' · '+pace[kind]:'')+'</h2>'
 if(l.length<5){box.innerHTML=title+'<p class="soft">São precisas pelo menos cinco partidas com rating.</p>';return}
 const versus=l.filter(p=>p.rival),span=Math.min(20,Math.max(3,Math.round(l.length/8))),mean=versus.reduce((a,p)=>a+p.rival,0)/versus.length
 const got=scoreOf(l),want=expected(l),gap=got-want,first=l[0].meu,last=l.at(-1).meu,top=l.reduce((a,p)=>p.meu>a.meu?p:a)
 box.innerHTML=title+'<p>'+(Math.abs(gap)<2?'Você rende o que o seu rating prevê':gap>0?'Você rende mais do que o seu rating prevê':'Você rende menos do que o seu rating prevê')+': fez '+Math.round(got)+'% dos pontos, e contra esses adversários o esperado era '+Math.round(want)+'%.</p>'+
  '<div class="figures"><div><b>'+count(last)+'</b><small>seu rating na última partida</small></div><div><b>'+(last>=first?'+':'−')+count(Math.abs(last-first))+'</b><small>desde '+dayOf(l[0].data)+'</small></div><div><b>'+count(top.meu)+'</b><small>seu ponto mais alto, em '+dayOf(top.data)+'</small></div><div><b>'+count(Math.round(mean))+'</b><small>rating médio dos adversários</small></div></div>'+
  timeChart('ratingChart',[{name:'Você',hue:'hueYou',pts:l.map(p=>({x:statDay(p.data),v:p.meu}))},{name:'Adversários',hue:'hueThem',pts:rolling(versus,span,w=>w.reduce((a,p)=>a+p.rival,0)/w.length)}],50)+
  '<p class="soft">A linha dos adversários é a média das últimas '+span+' partidas.'+(kinds.filter(k=>k[1].length).length>1?' Cada ritmo tem o seu rating; aqui aparece o mais jogado.':'')+'</p>'
}
const statHues=['hueYou','hueThem','hueThird']
function drawPhases(rated,list){
 const box=$('statPhases'),names=phaseNames[crazyMine()],l=rated.slice().reverse(),sum=(w,k)=>w.reduce((a,p)=>[a[0]+p.fases[k][0],a[1]+p.fases[k][1]],[0,0])
 if(l.length<8){box.innerHTML='<h2>Qualidade em cada fase</h2><p class="soft">'+(l.length?'Há só '+l.length+(l.length===1?' partida avaliada':' partidas avaliadas')+' neste filtro.':'Nenhuma partida avaliada neste filtro.')+' São precisas pelo menos oito.</p><div class="row"><button class="secondary" id="statExam" data-i="ScanSearch">Avaliar partidas</button></div>';decorate();$('statExam').onclick=()=>openExam(myBase(),{ritmo:stats.pace,meses:stats.months});return}
 const total=[0,1,2].map(k=>phaseIndex(sum(l,k))),known=total.map((v,k)=>[v,k]).filter(x=>x[0]!=null).sort((a,b)=>a[0]-b[0]),low=known[0],high=known.at(-1),span=Math.min(30,Math.max(6,Math.round(l.length/6)))
 const series=[0,1,2].map(k=>({name:names[k],hue:statHues[k],pts:rolling(l,span,w=>{const s=sum(w,k);return s[0]>=30?phaseIndex(s):null})})).filter(s=>s.pts.length>2)
 box.innerHTML='<h2>Qualidade em cada fase</h2><p>'+(high[0]-low[0]<2?'As fases estão equilibradas.':phaseText[crazyMine()][low[1]]+' é a sua fase mais fraca, e '+phaseText[crazyMine()][high[1]].toLowerCase()+' é a mais forte.')+'</p>'+
  '<div class="figures">'+names.map((n,k)=>'<div><b>'+(total[k]==null?'—':Math.round(total[k]))+'</b><small>'+n+'</small></div>').join('')+'</div>'+
  (series.length?timeChart('phaseChart',series,5):'')+
  '<p class="soft">Índice de 0 a 100: 100 é não perder nada em nenhum lance. Contado em '+count(l.length)+' partidas avaliadas, de '+count(list.length)+'. A linha junta as últimas '+span+'.</p>'
}

// --- Lances ---
const exampleList=(title,l,note)=>l?.length?'<details><summary>'+title+'</summary><div class="examples">'+l.map(x=>'<button data-game="'+x.id+'" data-ply="'+x.meio+'">'+esc(x.contra)+'<small>'+dayOf(x.data)+' · '+(note?note(x):'lance '+Math.ceil(x.meio/2))+'</small></button>').join('')+'</div></details>':''
function bindExamples(box){for(const x of box.querySelectorAll('[data-ply]'))x.onclick=async()=>{try{await openGame({base:myBase().id,id:+x.dataset.game});go(Math.min(path.length-1,+x.dataset.ply))}catch(e){say(e.message)}}}
function drawKinds(){
 const d=statSum,box=$('statMoves');if(!box||!d)return
 const mine=d.eu.reduce((a,x)=>a+x,0),his=d.ele.reduce((a,x)=>a+x,0),pc=(n,t)=>t?n*100/t:0,top=Math.max(...d.eu.map(n=>pc(n,mine)),1),show=v=>v&&v<1?decimal(v):Math.round(v)
 if(!mine){box.innerHTML='<h2>Seus lances</h2><p class="soft">Nenhuma partida avaliada neste filtro.</p>';return}
 const flaw=pc(d.eu[5]+d.eu[6],mine),theirs=pc(d.ele[5]+d.ele[6],his)
 box.innerHTML='<h2>Seus lances</h2><p>'+(mine<300?'São poucos lances avaliados para uma conclusão':Math.abs(flaw-theirs)<.7?'Você erra tanto quanto os seus adversários':flaw<theirs?'Você erra menos que os seus adversários':'Você erra mais que os seus adversários')+': '+decimal(flaw)+' erros a cada cem lances, contra '+decimal(theirs)+'.</p>'+
  '<table class="kinds"><thead><tr><th>Lance</th><th>Quantos</th><th colspan="2">Você</th><th>Eles</th></tr></thead><tbody>'+statKinds.map(([k,g,n],i)=>'<tr><td>'+gradeIcon(g)+n+'</td><td>'+count(d.eu[i])+'</td><td class="share"><i style="width:'+pc(d.eu[i],mine)*100/top+'%"></i></td><td><b>'+show(pc(d.eu[i],mine))+'%</b></td><td>'+show(pc(d.ele[i],his))+'%</td></tr>').join('')+'</tbody></table>'+
  exampleList('Seus últimos lances brilhantes',d.exemplos.brilhante)+exampleList('Seus últimos erros graves',d.exemplos.grave)+
  '<p class="soft">Em '+count(d.avaliadas)+(d.avaliadas===1?' partida avaliada.':' partidas avaliadas.')+' "Excelente" inclui o melhor lance do motor. "Brilhante" é uma entrega de material que o motor aprova.</p>'
 bindExamples(box)
}

// --- Mapa das peças ---
function drawMap(){
 const d=statSum,box=$('statMap');if(!box||!d)return
 const side=stats.mapSide,men=stats.men,sum=m=>men<0?Array.from({length:64},(_,s)=>m[side].reduce((a,x)=>a+x[s],0)):m[side][men],bad=stats.heat==='falhas'
 const n=sum(d.pousos),f=sum(d.falhas),q=sum(d.medidos),all=n.reduce((a,x)=>a+x,0),val=bad?q.map((x,s)=>x>=8?f[s]*100/x:null):n.map(x=>all?x*100/all:0),top=Math.max(...val.map(v=>v||0),.01)
 const sq=s=>'abcdefgh'[s%8]+((s>>3)+1),rank=val.map((v,s)=>[v,s]).filter(x=>x[0]&&(!bad||q[x[1]]>=20)).sort((a,b)=>b[0]-a[0]).slice(0,3),part=v=>v&&v<10?decimal(v):Math.round(v)
 let cells=''
 for(let i=0;i<64;i++){
  const k=side==='b'?63-i:i,s=(7-(k>>3))*8+k%8,v=val[s]
  cells+='<div class="'+(v==null?'none':v>top*.55?'hot':'')+'" style="--v:'+(v==null?0:Math.round(v*100/top))+'%" title="'+sq(s)+': '+(bad?q[s]?f[s]+' erros em '+q[s]+' lances avaliados':'nenhum lance avaliado':count(n[s])+(n[s]===1?' lance':' lances'))+'">'+(i%8?'':'<span>'+sq(s)[1]+'</span>')+(i<56?'':'<span class="file">'+sq(s)[0]+'</span>')+(bad&&v!=null||v&&v>=top*.12?'<b class="'+(v>top*.55?'strong':'')+'">'+part(v)+'</b>':'')+'</div>'
 }
 const whose=men<0?'das peças':statPlural[men]
 box.innerHTML='<h2>Mapa das peças</h2><p>'+(!rank.length?(bad?'Ainda há poucos lances avaliados desta peça.':'Esta peça não se moveu neste filtro.'):bad?'O maior risco '+whose+' está em '+rank.map(([v,s])=>sq(s)+' ('+Math.round(v)+'%)').join(', ')+'.':'As casas preferidas '+whose+': '+rank.map(([v,s])=>sq(s)+' ('+Math.round(v)+'%)').join(', ')+'.')+'</p>'+
  '<div class="mapTools">'+statChips('mapSide','Cor',[['w','De brancas'],['b','De pretas']],side)+statChips('heat','Mostrar',[['pousos','Onde param'],['falhas','Onde erram']],stats.heat)+'</div>'+
  '<div class="mapMen" role="group" aria-label="Peça"><button data-k="men" data-v="-1" aria-pressed="'+(men<0)+'">Todas</button>'+statMen.map((name,i)=>'<button data-k="men" data-v="'+i+'" aria-pressed="'+(men===i)+'" title="'+name+'" aria-label="'+name+'">'+piece('pnbrqk'[i],side)+'</button>').join('')+'</div>'+
  '<div class="heatBoard'+(bad?' risk':'')+'" role="img" aria-label="'+esc(rank.map(([v,s])=>sq(s)+' '+Math.round(v)+'%').join(', '))+'">'+cells+'</div><p class="soft">'+(bad?'De cada cem lances para a casa, quantos foram erro. Só casas com oito lances avaliados ou mais.':'De cada cem lances, quantos terminaram na casa. Frequência não quer dizer qualidade.')+'</p>'
 bindChips(box,drawMap)
}

// --- Aberturas ---
const gapText=g=>{const n=Math.round(Math.abs(g));return n?(g>0?'+':'−')+n+(n===1?' ponto':' pontos'):'igual'}
function drawOpenings(list){
 const box=$('statOpenings'),m=new Map()
 for(const p of list){
  if(p.ponto==null||!p.abertura||stats.side&&p.cor!==stats.side)continue
  const name=stats.deep?p.abertura:family(p.abertura),k=p.cor+name
  m.has(k)?m.get(k).l.push(p):m.set(k,{name,cor:p.cor,l:[p]})
 }
 const total=[...m.values()].reduce((a,o)=>a+o.l.length,0),rows=[...m.values()].map(o=>{const n=o.l.length,w=o.l.filter(p=>p.ponto===1).length,x=o.l.filter(p=>p.ponto===0).length,s=scoreOf(o.l),e=expected(o.l);return {...o,n,w,x,d:n-w-x,win:w*100/n,s,gap:e==null?null:s-e}})
 const by={n:(a,b)=>b.n-a.n,win:(a,b)=>b.win-a.win||b.n-a.n,gap:(a,b)=>(b.gap??-999)-(a.gap??-999)||b.n-a.n}[stats.sort];rows.sort((a,b)=>stats.sort==='n'?by(a,b):(b.n>=10)-(a.n>=10)||by(a,b))
 const firm=rows.filter(o=>o.n>=20&&o.gap!=null).sort((a,b)=>b.gap-a.gap),best=firm[0],worst=firm.at(-1),named=o=>o.name+' (de '+cnl(o.cor)+')',shown2=stats.all?rows:rows.slice(0,12)
 box.innerHTML='<h2>Aberturas</h2>'+(firm.length>1&&best.gap>2&&worst.gap<-2?'<p>'+esc(named(best))+' rende acima do esperado ('+Math.round(best.s)+'% dos pontos em '+best.n+' partidas). '+esc(named(worst))+' rende abaixo ('+Math.round(worst.s)+'% em '+worst.n+').</p>':'')+
  '<div class="mapTools">'+statChips('side','Cor',[['','As duas cores'],['w','Brancas'],['b','Pretas']],stats.side)+statChips('sort','Ordem',[['n','Mais jogadas'],['win','Mais vitórias'],['gap','Acima do esperado']],stats.sort)+'<label class="keep"><input type="checkbox" id="statDeep"'+(stats.deep?' checked':'')+'>Separar as variantes</label></div>'+
  '<div class="scrollX"><table class="openTable"><thead><tr><th>Abertura</th><th>Partidas</th><th>Uso</th><th>Vitórias, empates e derrotas</th><th>Vitórias</th><th title="Pontos feitos menos os que o rating dos adversários previa">Contra o esperado</th></tr></thead><tbody>'+shown2.map((o,i)=>'<tr'+(o.n<10?' class="few"':'')+'><td><button data-o="'+i+'"><i class="pawnDot '+o.cor+'" title="De '+cnl(o.cor)+'"></i>'+esc(o.name)+'</button></td><td>'+count(o.n)+'</td><td>'+decimal(o.n*100/total)+'%</td><td><span class="wdl" title="'+o.w+' vitórias, '+o.d+' empates, '+o.x+' derrotas"><i class="w" style="flex:'+o.w+'"></i><i class="d" style="flex:'+o.d+'"></i><i class="l" style="flex:'+o.x+'"></i></span></td><td><b>'+Math.round(o.win)+'%</b></td><td>'+(o.gap==null||o.n<10?'—':gapText(o.gap))+'</td></tr>').join('')+'</tbody></table></div>'+
  (rows.length>12?'<div class="row"><button class="secondary" id="statAll">'+(stats.all?'Mostrar menos':'Ver todas as '+rows.length)+'</button></div>':'')+'<p class="soft">Com menos de dez partidas a porcentagem engana, por isso elas aparecem mais apagadas. "Contra o esperado" desconta a força dos adversários.</p>'
 const again=()=>drawOpenings(list)
 bindChips(box,again);$('statDeep').onchange=()=>{stats.deep=$('statDeep').checked;again();$('statDeep').focus()}
 if($('statAll'))$('statAll').onclick=()=>{stats.all=!stats.all;again()}
 for(const x of box.querySelectorAll('[data-o]'))x.onclick=()=>{const o=shown2[+x.dataset.o];searchBase(myBase(),false,{filters:[...(stats.pace?[stats.pace]:[]),o.cor==='w'?'brancas':'pretas'],opening:o.name})}
}

// --- Variação de aberturas ---
// A chance de duas partidas ao acaso terem aberturas diferentes, de 0 a 100. Não depende de quantas partidas entram.
function variety(l){
 const m={},n=l.length;for(const p of l){const k=family(p.abertura);m[k]=(m[k]||0)+1}
 return n>1?100-Object.values(m).reduce((a,x)=>a+x*(x-1),0)*100/(n*(n-1)):null
}
function drawVariety(list){
 const box=$('statVariety'),named=list.filter(p=>p.abertura).reverse(),by={w:named.filter(p=>p.cor==='w'),b:named.filter(p=>p.cor==='b')},title='<h2>Quanto você varia as aberturas</h2>'
 if(by.w.length<10||by.b.length<10){box.innerHTML=title+'<p class="soft">São precisas pelo menos dez partidas de cada cor.</p>';return}
 // A estreia conta no histórico inteiro, em qualquer ritmo: o filtro não transforma abertura antiga em novidade.
 const debut=new Map(),turn=new Map(),times={};let k=0
 for(const p of myGames.slice().reverse()){if(!p.abertura)continue;const o=p.cor+family(p.abertura);times[o]=(times[o]||0)+1;turn.set(p,[times[o],k++]);if(!debut.has(o))debut.set(o,p)}
 const v={w:variety(by.w),b:variety(by.b)},word=x=>x>=85?'varia bastante':x>=65?'varia um pouco':'joga quase sempre o mesmo',same=word(v.w)===word(v.b)
 const kinds=c=>new Set(by[c].map(p=>family(p.abertura))).size,span=Math.min(40,Math.max(10,Math.round(Math.min(by.w.length,by.b.length)/6)))
 const series=[['w','De brancas','hueYou'],['b','De pretas','hueThem']].map(([c,name,hue])=>({name,hue,pts:rolling(by[c],span,w=>w.length>=span?variety(w):null)})).filter(s=>s.pts.length>2)
 // As cem primeiras partidas ficam fora da conta de novidade: no começo do histórico tudo parece estreia.
 const late=named.filter(p=>turn.get(p)[1]>=100),fresh=late.filter(p=>turn.get(p)[0]<=5),known=late.filter(p=>turn.get(p)[0]>5),gain=l=>scoreOf(l)-expected(l)
 const news=named.filter(p=>turn.get(p)[1]>=100&&debut.get(p.cor+family(p.abertura))===p).reverse()
 let effect=''
 if(fresh.length>=20&&known.length>=20){
  const d=gain(fresh)-gain(known)
const against=x=>Math.abs(x)<1?'o esperado':gapText(x)+' contra o esperado'
  effect='<p>'+(Math.abs(d)<5?'Abertura nova não muda os seus resultados':d>0?'Você rende mais nas aberturas novas':'Você rende menos nas aberturas novas')+'. Nas cinco primeiras partidas de cada uma fez '+Math.round(scoreOf(fresh))+'% dos pontos ('+against(gain(fresh))+', em '+count(fresh.length)+' partidas). Nas que já conhecia, '+Math.round(scoreOf(known))+'% ('+against(gain(known))+', em '+count(known.length)+').</p>'
 }
 box.innerHTML=title+'<p>'+(same?'Com as duas cores você '+word(v.w):'De brancas você '+word(v.w)+'; de pretas, '+word(v.b))+'. De 0, sempre a mesma abertura, a 100, nunca repetir:</p>'+
  '<div class="figures"><div><b>'+Math.round(v.w)+'<em> de 100</em></b><small>de brancas, em '+kinds('w')+' aberturas diferentes</small></div><div><b>'+Math.round(v.b)+'<em> de 100</em></b><small>de pretas, em '+kinds('b')+' aberturas diferentes</small></div><div><b>'+decimal(late.length?news.length*100/late.length:0)+'%</b><small>das partidas foram estreias suas</small></div></div>'+
  (series.length?timeChart('varietyChart',series,5):'')+effect+
  (news.length?'<details><summary>Suas estreias mais recentes</summary><div class="examples">'+news.slice(0,12).map((p,i)=>'<button data-new="'+i+'">'+esc(family(p.abertura))+'<small>de '+cnl(p.cor)+' · '+dayOf(p.data)+' · '+resultWord(p)+'</small></button>').join('')+'</div></details>':'')+
  '<p class="soft">O índice é a chance de duas partidas suas, tiradas ao acaso, terem aberturas diferentes. A linha usa as últimas '+span+' de cada cor. Parte da variação vem do adversário, que também escolhe a abertura.</p>'
 for(const x of box.querySelectorAll('[data-new]'))x.onclick=async()=>{try{await openGame({base:myBase().id,id:news[+x.dataset.new].id})}catch(e){say(e.message)}}
}

// --- Álbum: as aberturas que existem e as que a pessoa já jogou ---
let albumNames=null
// "Gambito do Rei Aceito" e "Gambito do Rei Recusado" são o mesmo Gambito do Rei.
const mother=s=>family(s).replace(/, (com|with) .*$/,'').replace(/ (Aceit[oa]|Recusad[oa]|Accepted|Declined|Refused)$/,'')
function drawAlbum(){
 const box=$('statAlbum')
 // Os três primeiros sinais de cada nome são o código da abertura.
 albumNames??=new Set((typeof openingData.names==='string'?openingData.names.split('|'):openingData.names).map(x=>x.slice(3)))
 const all=[...new Set([...albumNames].map(mother))].sort((a,b)=>a.localeCompare(b,lingua)),times={w:{},b:{}},lines=new Set()
 for(const p of myGames){if(!albumNames.has(p.abertura))continue;const f=mother(p.abertura);times[p.cor][f]=(times[p.cor][f]||0)+1;lines.add(p.abertura)}
 const n=f=>(times.w[f]||0)+(times.b[f]||0),have=all.filter(n),once=have.filter(f=>n(f)===1).length,pc=(a,b)=>a*100/b,part=v=>v<10?decimal(v):Math.round(v)
 const bar=(a,b)=>'<span class="whole"><i style="width:'+pc(a,b)+'%"></i></span>'
 box.innerHTML='<h2>Quanto do xadrez você já jogou</h2><p>Das '+count(all.length)+' aberturas com nome, '+count(have.length)+' já apareceram nas suas partidas'+(once?', '+count(once)+' delas uma única vez':'')+'.</p>'+
  '<div class="covers"><div><b>'+part(pc(have.length,all.length))+'%</b><small>das aberturas: '+count(have.length)+' de '+count(all.length)+'</small>'+bar(have.length,all.length)+'</div><div><b>'+part(pc(lines.size,albumNames.size))+'%</b><small>das variantes: '+count(lines.size)+' de '+count(albumNames.size)+'</small>'+bar(lines.size,albumNames.size)+'</div></div>'+
  '<details><summary>Ver o álbum das aberturas</summary><p class="soft">Clique num nome para ver os lances. As apagadas você ainda não jogou.</p><div class="album">'+all.map(f=>n(f)?'<button data-have="'+esc(f)+'" title="'+(times.w[f]||0)+' de brancas, '+(times.b[f]||0)+' de pretas">'+esc(f)+'<b>'+count(n(f))+'</b></button>':'<button class="never" data-have="'+esc(f)+'" title="Você ainda não jogou">'+esc(f)+'</button>').join('')+'</div></details>'+
  '<p class="soft">Conta todas as suas partidas desta base, em qualquer ritmo e período. A lista é a do Lichess, e muitas dessas aberturas são raras: ninguém precisa jogar todas.</p>'
 for(const x of box.querySelectorAll('[data-have]'))x.onclick=()=>playOpening(x.dataset.have)
}

// --- Resultado por grupo de partidas ---
// Cada grupo: nome, partidas, pontos em % e o esperado pelo rating dos dois.
const statGroups={
 turno:['Hora do dia',[['0','Madrugada'],['1','Manhã'],['2','Tarde'],['3','Noite']],'No relógio deste computador. A madrugada vai até as 6h, a manhã até o meio-dia e a tarde até as 18h.'],
 dia:['Dia da semana',[['0','Segunda'],['1','Terça'],['2','Quarta'],['3','Quinta'],['4','Sexta'],['5','Sábado'],['6','Domingo']],''],
 ordem:['Partidas seguidas',[['1','A primeira'],['2','A segunda'],['3','A terceira'],['4','Da quarta à quinta'],['6','Da sexta em diante']],'Conta como seguida a partida que começa até meia hora depois do fim da anterior, em qualquer ritmo.'],
 antes:['Depois do último resultado',[['1.0','Depois de vencer'],['0.5','Depois de empatar'],['0.0','Depois de perder']],'Só partidas seguidas, sem meia hora de descanso no meio.'],
 rival:['Força do adversário',[['fraco','Mais fraco que você'],['igual','Do seu nível'],['forte','Mais forte que você']],'Do seu nível: até 50 pontos de rating para cima ou para baixo.'],
 roque:['Seu roque',[['p','Roque pequeno'],['g','Roque grande'],['sem','Sem rocar']],'Só partidas de 15 lances ou mais, porque quem perde cedo nem chega a rocar.'],
 lados:['Roques dos dois lados',[['mesmo','Do mesmo lado'],['opostos','Em lados opostos']],'Só partidas em que os dois rocaram. Em lados opostos, o jogo costuma ser de ataque.'],
 damas:['Com ou sem as damas',[['com','Damas no tabuleiro'],['sem','Damas trocadas']],'A posição depois do lance 25, nas partidas que chegaram lá.'],
 final:['Finais por tipo',[['peoes','De peões'],['torres','De torres'],['menores','De peças menores'],['torre-menor','De torre e peça menor'],['damas','Com damas']],'Final: até seis peças além de reis e peões. O tipo é o que mais durou na partida.']}
function groupRows(k){return statGroups[k][1].map(([v,name])=>{const [n,s,e]=statSum.habitos[k][v]||[0];return {k,name,n,s,e,gap:n?s-e:0,z:n?(s-e)*Math.sqrt(n)/49:0}}).filter(r=>r.n)}
// Só vira conclusão o que o acaso dificilmente explica. Com mais grupos lado a lado, a exigência sobe.
const firmRows=rows=>rows.filter(r=>r.n>=20&&Math.abs(r.z)>=(rows.length>4?2.5:2)).sort((a,b)=>Math.abs(b.z)-Math.abs(a.z))
const firmText=r=>'<b>'+r.name+'</b>: '+Math.round(r.s)+'% dos pontos em '+count(r.n)+' partidas, e o esperado era '+Math.round(r.e)+'%.'
function drawGroup(id,k){
 const box=$(id),[title,,note]=statGroups[k],rows=groupRows(k),firm=firmRows(rows),top=Math.max(15,...rows.filter(r=>r.n>=10).map(r=>Math.abs(r.gap)))
 if(!rows.length){box.remove();return}
 box.innerHTML='<h2>'+title+'</h2><p>'+(firm.length?firm.slice(0,2).map(firmText).join(' '):'Nenhuma diferença firme até aqui. O que aparece cabe no acaso.')+'</p>'+
  '<table class="groups"><thead><tr><th></th><th>Partidas</th><th>Pontos</th><th colspan="2">Contra o esperado</th></tr></thead><tbody>'+rows.map(r=>'<tr'+(r.n<10?' class="few"':'')+'><td>'+r.name+'</td><td>'+count(r.n)+'</td><td><b>'+Math.round(r.s)+'%</b></td><td class="gap"><i class="'+(r.gap<0?'less':'more')+'" style="width:'+Math.min(50,Math.abs(r.gap)*50/top)+'%"></i></td><td>'+(Math.round(r.gap)?(r.gap>0?'+':'−')+Math.round(Math.abs(r.gap)):'0')+'</td></tr>').join('')+'</tbody></table>'+(note?'<p class="soft">'+note+'</p>':'')
}
function drawHabits(){drawGroup('statHour','turno');drawGroup('statDay','dia');drawGroup('statOrder','ordem');drawGroup('statAfter','antes');drawGroup('statRival','rival')}
// O que já dá para afirmar, com o caminho para o quadro de onde saiu.
function drawSigns(){
 const box=$('statSigns'),all=Object.keys(statGroups).flatMap(k=>firmRows(groupRows(k))).sort((a,b)=>Math.abs(b.z)-Math.abs(a.z)),good=all.filter(r=>r.z>0).slice(0,3),weak=all.filter(r=>r.z<0).slice(0,3)
 if(!all.length){
  const wider=stats.pace||stats.months
  box.innerHTML='<h2>O que os resultados já mostram</h2><p>Com estas partidas, nada se destaca além do acaso.'+(wider?' Com mais partidas, as diferenças ficam mais claras.':'')+'</p>'+(wider?'<div class="row"><button class="secondary" id="statWider">Ver todas as partidas</button></div>':'')
  if(wider)$('statWider').onclick=()=>{stats.pace='';stats.months=0;drawStats()}
  return
 }
 const side=(title,l)=>l.length?'<div><h3>'+title+'</h3>'+l.map(r=>'<button data-sign="'+r.k+'"><span><small>'+statGroups[r.k][0]+'</small>'+firmText(r)+'</span></button>').join('')+'</div>':''
 box.innerHTML='<h2>O que os resultados já mostram</h2><div class="signs">'+side('Acima do esperado',good)+side('Abaixo do esperado',weak)+'</div><p class="soft">Só aparece aqui o que dificilmente é acaso. "Esperado" é o que o rating dos dois previa.</p>'
 const habit=['turno','dia','ordem','antes','rival'],home={turno:'statHour',dia:'statDay',ordem:'statOrder',antes:'statAfter',rival:'statRival',roque:'statCastle',lados:'statSides',damas:'statQueens',final:'statFinals'}
 for(const x of box.querySelectorAll('[data-sign]'))x.onclick=()=>{const k=x.dataset.sign;stats.tab=habit.includes(k)?'habitos':'lances';drawStats();$(home[k])?.scrollIntoView({block:'center'})}
}

// --- Relógio e estilo ---
function drawPlay(){
 drawMachine();drawKinds();drawMap();drawClock();drawThink();drawStyle();drawEnds()
 drawGroup('statCastle','roque');drawGroup('statSides','lados');drawGroup('statQueens','damas');drawGroup('statFinals','final')
}
const perMove=([n,s])=>n?s/n:0
function drawClock(){
 const box=$('statClock'),{partidas,fases:[me,his]}=statSum.habitos.tempo,names=phaseNames[crazyMine()]
 if(!partidas){box.remove();return}
 const all=me.reduce((a,x)=>a+x[1],0),far=me.map((x,i)=>[perMove(x)-perMove(his[i]),i]).sort((a,b)=>Math.abs(b[0])-Math.abs(a[0]))[0],rel=perMove(his[far[1]])?Math.abs(far[0])/perMove(his[far[1]]):0,top=Math.max(...me.map(perMove),...his.map(perMove))
 box.innerHTML='<h2>Tempo por fase</h2><p>'+(rel<.07?'Você usa o relógio como os seus adversários.':phaseText[crazyMine()][far[1]]+' é onde você mais difere: gasta '+decimal(perMove(me[far[1]]))+' segundos por lance, e eles, '+decimal(perMove(his[far[1]]))+'.')+'</p>'+
  '<table class="kinds"><thead><tr><th>Fase</th><th>Do seu tempo</th><th colspan="2">Você, por lance</th><th>Eles</th></tr></thead><tbody>'+me.map((x,i)=>'<tr><td>'+names[i]+'</td><td>'+Math.round(all?x[1]*100/all:0)+'%</td><td class="share"><i style="width:'+perMove(x)*100/top+'%"></i></td><td><b>'+decimal(perMove(x))+' s</b></td><td>'+decimal(perMove(his[i]))+' s</td></tr>').join('')+'</tbody></table><p class="soft">Em '+count(partidas)+' partidas com relógio.</p>'
}
const thinkNames=['Menos de 3 s','3 a 9 s','10 a 29 s','30 a 59 s','Um minuto ou mais']
function drawThink(){
 const box=$('statThink'),d=statSum.habitos.tempo,rows=d.faixas.map((x,i)=>[thinkNames[i],...x]).filter(x=>x[1]>=20)
 if(!rows.length){box.remove();return}
 const top=Math.max(...rows.map(x=>x[3]),1)
 box.innerHTML='<h2>Pensar e acertar</h2>'+(d.graves>=20?'<p>'+Math.round(d.pressa*100/d.graves)+'% dos seus erros graves saíram em menos de cinco segundos, com pelo menos um quarto do relógio sobrando: '+count(d.pressa)+' de '+count(d.graves)+'.</p>':'')+
  '<table class="kinds"><thead><tr><th>Tempo no lance</th><th>Lances</th><th colspan="2">Erros a cada cem</th></tr></thead><tbody>'+rows.map(([name,n,,e])=>'<tr><td>'+name+'</td><td>'+count(n)+'</td><td class="share"><i style="width:'+e*100/top+'%"></i></td><td><b>'+decimal(e)+'</b></td></tr>').join('')+'</tbody></table>'+
  exampleList('Erros graves feitos às pressas',d.exemplos)+'<p class="soft">Errar mais quando pensa muito não quer dizer que pensar atrapalha: as posições difíceis pedem mais tempo. Fora da conta: a abertura, as partidas já decididas e o apuro de tempo.</p>'
 bindExamples(box)
}
function drawStyle(){
 const box=$('statStyle'),h=statSum.habitos,[me,his]=h.estilo,per=(x,i)=>x[0]?x[i]*100/x[0]:0,long=h.roques[2]
 const rows=[['Capturas','captura mais','captura menos',1],['Xeques','dá mais xeques','dá menos xeques',2],['Lances de peão','move mais os peões','move menos os peões',3],['Peças no campo do outro','põe mais peças no campo do adversário','põe menos peças no campo do adversário',4]].map(([n,up,down,i])=>({n,up,down,a:per(me,i),b:per(his,i)}))
 if(long)rows.push({n:'Partidas com roque',up:'roca mais',down:'roca menos',a:h.roques[0]*100/long,b:h.roques[1]*100/long})
 const marks=rows.filter(r=>r.b&&Math.abs(r.a/r.b-1)>=.05).sort((x,y)=>Math.abs(y.a/y.b-1)-Math.abs(x.a/x.b-1)).slice(0,3).map(r=>r.a>r.b?r.up:r.down)
 box.innerHTML='<h2>Retrato do estilo</h2><p>'+(marks.length?'Comparado com os seus adversários, você '+marks.join(', ').replace(/, ([^,]*)$/,' e $1')+'.':'Você joga num estilo parecido com o dos seus adversários.')+'</p>'+
  '<table class="kinds"><thead><tr><th>A cada cem</th><th>Você</th><th>Eles</th></tr></thead><tbody>'+rows.map(r=>'<tr><td>'+r.n+'</td><td><b>'+decimal(r.a)+'</b></td><td>'+decimal(r.b)+'</td></tr>').join('')+'</tbody></table><p class="soft">As partidas duram em média '+Math.round(h.duracao)+' lances. O roque é contado a cada cem partidas de 15 lances ou mais; o resto, a cada cem lances.</p>'
}
function drawEnds(){
 const box=$('statEnds'),f=statSum.habitos.fins,ways=[['mate','Mate'],['abandono','Desistência'],['tempo','Tempo']],sum=o=>Object.values(o).reduce((a,x)=>a+x,0),w=sum(f.vitoria),l=sum(f.derrota),pc=(o,k,t)=>t?(o[k]||0)*100/t:0
 if(!w&&!l){box.remove();return}
 const wt=pc(f.vitoria,'tempo',w),lt=pc(f.derrota,'tempo',l)
 box.innerHTML='<h2>Como as partidas terminam</h2><p>'+(Math.abs(wt-lt)<4?'O relógio decide vitórias e derrotas na mesma medida.':wt>lt?'O relógio trabalha a seu favor.':'O relógio trabalha contra você.')+' No tempo saíram '+Math.round(wt)+'% das suas vitórias e '+Math.round(lt)+'% das suas derrotas.</p>'+
  '<table class="kinds"><thead><tr><th>Fim</th><th>Vitórias</th><th></th><th>Derrotas</th><th></th></tr></thead><tbody>'+ways.map(([k,n])=>'<tr><td>'+n+'</td><td>'+count(f.vitoria[k]||0)+'</td><td><b>'+Math.round(pc(f.vitoria,k,w))+'%</b></td><td>'+count(f.derrota[k]||0)+'</td><td><b>'+Math.round(pc(f.derrota,k,l))+'%</b></td></tr>').join('')+'</tbody></table>'
}

// --- Pizzas ---
// Cada fatia: [nome, quantas, cor]. A legenda traz o número, porque a fatia sozinha não se lê com precisão.
function pie(title,parts,unit){
 const all=parts.reduce((a,p)=>a+p[1],0),own=parts.filter(p=>p[1]);if(!all)return ''
 let turn=0
 const dot=t=>(50+48*Math.sin(t*2*Math.PI)).toFixed(3)+' '+(50-48*Math.cos(t*2*Math.PI)).toFixed(3),pc=n=>{const v=n*100/all;return v<1?'<1':v>99&&v<100?'>99':Math.round(v)}
 const cut=own.map(([name,n,hue])=>{const a=turn,z=turn+=n/all,tip='<title>'+esc(name)+': '+count(n)+' '+unit+', '+pc(n)+'%</title>';return own.length===1?'<circle class="'+hue+'" cx="50" cy="50" r="48">'+tip+'</circle>':'<path class="'+hue+'" d="M50 50L'+dot(a)+'A48 48 0 '+(z-a>.5?1:0)+' 1 '+dot(z)+'z">'+tip+'</path>'}).join('')
 return '<figure class="pie">'+(title?'<h3>'+title+'</h3>':'')+'<svg viewBox="0 0 100 100" role="img" aria-label="'+esc(own.map(p=>p[0]+' '+pc(p[1])+'%').join(', '))+'">'+cut+'</svg><figcaption>'+parts.map(([name,n,hue])=>'<span><i class="'+hue+'"></i>'+esc(name)+'<b>'+(n?pc(n):0)+'%</b><small>'+count(n)+'</small></span>').join('')+'</figcaption></figure>'
}
function drawPies(list){
 const box=$('statPies'),d=statSum;if(!box||!d)return
 const f=d.habitos.fins,sum=o=>Object.values(o).reduce((a,x)=>a+x,0),ends=o=>[['Mate',o.mate||0,'hueYou'],['Desistência',o.abandono||0,'hueThem'],['Tempo',o.tempo||0,'hueThird'],...(sum(o)-(o.mate||0)-(o.abandono||0)-(o.tempo||0)?[['Outro',sum(o)-(o.mate||0)-(o.abandono||0)-(o.tempo||0),'hueRest']]:[])]
 const got=v=>list.filter(p=>p.ponto===v).length,names=phaseNames[crazyMine()]
 const all=[pie('Resultados',[['Vitórias',got(1),'hueYou'],['Empates',got(.5),'hueRest'],['Derrotas',got(0),'hueThem']],'partidas'),pie('Como você vence',ends(f.vitoria),'vitórias'),pie('Como você perde',ends(f.derrota),'derrotas'),
  sum(d.onde)>=20?pie('Onde você erra feio',names.map((n,k)=>[n,d.onde[k],statHues[k]]),'erros graves'):''].join('')
 if(!all)return box.remove()
 box.innerHTML='<h2>Em pizza</h2><div class="pies">'+all+'</div>'+(sum(d.onde)>=20?'<p class="soft">"Onde você erra feio" conta os erros graves das '+count(d.avaliadas)+' partidas avaliadas.</p>':'')
}

// --- Lances de máquina ---
const rankNames=['O melhor lance','O segundo melhor','O terceiro melhor','Outro lance'],rankHues=['rank1','rank2','rank3','hueRest']
async function drawMachine(){
 const box=$('statMachine'),m=statSum.maquina,mine=statTicket;if(!box)return
 const add=l=>l.reduce((a,x)=>a.map((v,i)=>v+x[i]),[0,0,0,0]),me=add(m.fases[0]),his=add(m.fases[1]),total=l=>l.reduce((a,x)=>a+x,0),pc=(l,i)=>total(l)?l[i]*100/total(l):0,top3=l=>pc(l,0)+pc(l,1)+pc(l,2),names=phaseNames[crazyMine()]
 const gap=pc(me,0)-pc(his,0),few=total(me)<300
 box.innerHTML='<h2>Lances de máquina</h2>'+(m.partidas?'<p>'+Math.round(pc(me,0))+' em cada cem lances seus foram o melhor lance do motor. Com o segundo e o terceiro, são '+Math.round(top3(me))+'. '+(few?'Ainda são poucos lances para comparar.':Math.abs(gap)<1.5?'Os seus adversários ficam no mesmo nível.':gap>0?'Você acerta o melhor lance mais do que os seus adversários.':'Os seus adversários acertam o melhor lance mais do que você.')+'</p>'+
  '<div class="cards two machine">'+pie('',rankNames.map((n,i)=>[n,me[i],rankHues[i]]),'lances seus')+'<div><table class="kinds"><thead><tr><th>A cada cem</th><th>Você</th><th>Eles</th></tr></thead><tbody>'+rankNames.map((n,i)=>'<tr><td>'+n+'</td><td><b>'+decimal(pc(me,i))+'</b></td><td>'+decimal(pc(his,i))+'</td></tr>').join('')+'</tbody></table>'+
  '<table class="kinds"><thead><tr><th>O melhor lance, por fase</th><th>Você</th><th>Eles</th></tr></thead><tbody>'+names.map((n,k)=>'<tr><td>'+n+'</td>'+[m.fases[0][k],m.fases[1][k]].map((l,j)=>{const v=total(l)>=30?decimal(pc(l,0))+'%':'—';return '<td>'+(j?v:'<b>'+v+'</b>')+'</td>'}).join('')+'</tr>').join('')+'</tbody></table>'+
  exampleList('Suas partidas mais parecidas com as da máquina',m.melhores.map(x=>({...x,meio:0})),x=>x.parte+'% em '+x.lances+' lances')+'</div></div>':
  '<p>De cada cem lances seus, quantos o motor também faria? Para saber, ele precisa passar pelas partidas e procurar os três melhores lances de cada posição.</p>')+
  '<div id="machineMore"></div><div id="task" hidden></div><p class="bad" id="baseErr" role="alert"></p><p class="soft">'+(m.partidas?'Contado em '+count(m.partidas)+(m.partidas===1?' partida, ':' partidas, ')+'com '+count(total(me))+' lances seus. ':'')+'Ficam de fora os lances do livro de aberturas e os lances únicos. Acertar o melhor lance é mais fácil numa troca óbvia do que numa posição difícil, então o número serve mais para comparar períodos do que partidas.</p>'
 bindExamples(box)
 const b=myBase(),filtros={ritmo:stats.pace,meses:stats.months}
 taskView=()=>{statSum=null;openStats()};drawTask()
 try{
  const p=await ask('maquina-previsao',{base:b.id,filtros});if(mine!==statTicket||!box.isConnected||!p.faltam)return
  const go=(n,main)=>'<button class="'+(main?'primary':'secondary')+'" data-job data-count="'+n+'">'+(n===p.faltam?(n===1?'Contar na partida que falta':'Contar nas '+count(n)+' que faltam'):'Contar nas últimas '+n)+' · cerca de '+lasts(n*p.cada)+'</button>'
  $('machineMore').innerHTML='<div class="row">'+(p.faltam>60?go(50,!m.partidas)+go(p.faltam):go(p.faltam,!m.partidas))+'</div>'
  for(const x of box.querySelectorAll('[data-count]')){x.disabled=!!task?.fase;x.onclick=()=>run('maquina-contar',{base:b.id,filtros,quantas:+x.dataset.count})}
 }catch(e){if(box.isConnected)$('baseErr').textContent=e.message}
}

// --- Raio-x: o que só aparece com todas as partidas avaliadas ---
// Duas proporções comparadas: [acertos, total] da pessoa e dos adversários. Acima de 2,5 dificilmente é acaso.
const proofOf=([a,n],[b,m])=>{if(n<50||m<50)return 0;const p=(a+b)/(n+m);return (a/n-b/m)/Math.sqrt(p*(1-p)*(1/n+1/m)||1)}
const shareOf=(a,n)=>n?a*100/n:0
const sheet=(rows,first='A cada cem')=>'<table class="kinds"><thead><tr><th>'+first+'</th><th>Você</th><th>Eles</th></tr></thead><tbody>'+rows.map(([n,a,b])=>'<tr><td>'+n+'</td><td><b>'+a+'</b></td><td>'+b+'</td></tr>').join('')+'</tbody></table>'
async function drawDeep(b){
 const f=statSum.fundo,box=$('statVerdict'),mine=statTicket;if(!box)return
 if(f.partidas<20){
  for(const x of ['statLead','statHold','statPunish','statChain','statOnly'])$(x)?.closest('.cards')?.remove(),$(x)?.remove()
  box.innerHTML='<h2>Raio-x</h2><p>'+(f.partidas?'Só '+count(f.partidas)+(f.partidas===1?' partida avaliada':' partidas avaliadas')+' neste filtro.':'Nenhuma partida avaliada neste filtro.')+' São precisas pelo menos vinte para dizer alguma coisa.</p><div class="row"><button class="primary" id="deepExam" data-i="ScanSearch">Avaliar partidas</button></div>'
  decorate();$('deepExam').onclick=()=>openExam(b,{ritmo:stats.pace,meses:stats.months});return
 }
 drawLead(f);drawHold(f);drawPunish(f);drawChain(f);drawOnly(f)
 box.innerHTML='<h2>Pontos fortes e fracos</h2><p class="soft" role="status">Comparando com os seus adversários…</p>'
 let d
 try{d=await ask('parecer',{base:b.id,filtros:filtersOf({ritmo:stats.pace,meses:stats.months})})}catch(e){if(mine===statTicket&&box.isConnected)box.innerHTML='<h2>Pontos fortes e fracos</h2><p class="bad">'+esc(e.message)+'</p>';return}
 if(mine!==statTicket||!box.isConnected)return
 // O que o raio-x mede a mais entra nas mesmas listas, só quando a diferença é firme.
 const more=[],add=(a,z,good,bad)=>{if(Math.abs(z)>=2.5)more.push({good:z>0,text:z>0?good:bad,to:a})}
 const [p,q]=f.castigo,[u,v]=f.unico,[c,e]=f.sequencia
 add('statPunish',proofOf([p[1],p[0]],[q[1],q[0]]),'Aproveita mais os erros do adversário do que eles aproveitam os seus.','Deixa passar mais erros do adversário do que eles deixam passar os seus.')
 add('statOnly',proofOf([u[1],u[0]],[v[1],v[0]]),'Acha mais o lance único do que os adversários.','Acha menos o lance único do que os adversários.')
 add('statChain',-proofOf([c[1],c[0]],[e[1],e[0]]),'Depois de um erro, recompõe-se melhor do que os adversários.','Depois de um erro, erra de novo mais do que os adversários.')
 const list=(key,good,none)=>{const l=[...d[key].map((a,i)=>'<li><p>'+esc(finding(a))+(basis(a)?'<small>'+basis(a)+'</small>':'')+'</p>'+(a.exemplos.length?'<div class="cases">'+a.exemplos.map((x,j)=>'<button data-case="'+key+'-'+i+'-'+j+'">'+esc(x.contra)+(x.lance?' · lance '+Math.ceil(x.lance/2):'')+'</button>').join('')+'</div>':'')+(good?'':'<button class="secondary" data-fix="'+i+'">'+remedy(a)[0]+'</button>')+'</li>'),...more.filter(x=>x.good===good).map(x=>'<li><p>'+x.text+'</p><button class="secondary" data-see="'+x.to+'">Ver os números</button></li>')];return l.length?'<ol class="findings">'+l.join('')+'</ol>':'<p class="soft">'+none+'</p>'}
 box.innerHTML='<h2>'+verdictWord(d).replace(/^Joga(?= )/,'Você joga').replace(/^Plays(?= )/,'You play')+'</h2><p>Precisão média de '+Math.round(d.nota[0])+'%, contra '+Math.round(d.nota[1])+'% dos adversários, em '+count(d.avaliadas)+' partidas avaliadas.'+(d.previsto!=null?' Você fez '+d.pontos+'% dos pontos; o rating previa '+d.previsto+'%.':'')+'</p>'+
  '<div class="cards two"><div><h3>Pontos fortes</h3>'+list('fortes',true,'Nada se destaca com segurança acima dos adversários.')+'</div><div><h3>Pontos fracos</h3>'+list('fracos',false,'Nada se destaca com segurança abaixo dos adversários.')+'</div></div><div class="row"><button class="secondary" id="deepMore" data-i="ChevronRight">Abrir o parecer completo</button></div>'
 decorate()
 $('deepMore').onclick=()=>{Object.assign(judged,{ritmo:stats.pace||'',cor:'',meses:stats.months});openVerdict()}
 for(const x of box.querySelectorAll('[data-see]'))x.onclick=()=>$(x.dataset.see)?.scrollIntoView({block:'center',behavior:'smooth'})
 for(const x of box.querySelectorAll('[data-fix]'))x.onclick=()=>{const a=d.fracos[+x.dataset.fix],what=remedy(a)[1];if(what==='opening')openXray(a.onde[0],a.onde[1]);else train(what)}
 for(const x of box.querySelectorAll('[data-case]'))x.onclick=()=>{const [k,i,j]=x.dataset.case.split('-'),o=d[k][i].exemplos[j];openGame({base:b.id,id:o.id}).then(()=>{if(o.lance&&path[o.lance])go(o.lance)}).catch(e=>say(e.message))}
}
const endText=x=>x.ponto===.5?'empate':'derrota'
function drawLead(f){
 const [[me,his],[won,theirs]]=f.vantagem,box=$('statLead'),rate=x=>shareOf(x[1],x[0]),gap=rate(me)-rate(his),extra=Math.round(-gap*me[0]/100)
 if(me[0]<10||his[0]<10)return box.remove()
 box.innerHTML='<h2>Vantagem desperdiçada</h2><p>Com vantagem clara você fez '+Math.round(rate(me))+'% dos pontos. Os adversários, na mesma situação, '+Math.round(rate(his))+'%.'+(gap<-3&&extra>0?' Se convertesse como eles, teria '+count(extra)+(extra===1?' ponto':' pontos')+' a mais.':gap>3?' Você converte melhor do que eles.':'')+(me[2]>=10&&me[3]*100/me[2]>=30?' Das '+count(me[2])+' derrotas depois de estar na frente, '+count(me[3])+' foram por tempo esgotado.':'')+'</p>'+
  sheet([['Partidas com vantagem clara',count(me[0]),count(his[0])],['Pontos feitos nelas',Math.round(rate(me))+'%',Math.round(rate(his))+'%'],...(won[0]>=10&&theirs[0]>=10?[['Pontos com a posição ganha',Math.round(rate(won))+'%',Math.round(rate(theirs))+'%']]:[]),['Derrotas depois de estar ganhando',count(me[2]),count(his[2])],['Dessas derrotas, por tempo esgotado',count(me[3]),count(his[3])]],'')+
  exampleList('Vantagens que escaparam',f.fora,x=>endText(x)+(x.meio?', lance '+Math.ceil(x.meio/2):', sem um erro único'))+'<p class="soft">Vantagem clara: 80% de chance de vitória ou mais, por dois lances seguidos. Posição ganha: 95%.</p>'
 bindExamples(box)
}
function drawHold(f){
 const [[me,his],[won,theirs]]=f.vantagem,box=$('statHold'),kept=x=>shareOf(x[0]-x[1],x[0]),a=kept(his),b=kept(me)
 if(me[0]<10||his[0]<10)return box.remove()
 box.innerHTML='<h2>Resistência</h2><p>Em desvantagem clara você ainda salvou '+Math.round(a)+'% dos pontos. Os adversários salvaram '+Math.round(b)+'% contra você.'+(Math.abs(a-b)<3?' Ninguém se entrega mais fácil.':a>b?' Você se defende melhor do que eles.':' Eles resistem mais: vale continuar criando problemas quando a posição está ruim.')+'</p>'+
  sheet([['Partidas em desvantagem clara',count(his[0]),count(me[0])],['Pontos salvos nelas',Math.round(a)+'%',Math.round(b)+'%'],...(won[0]>=10&&theirs[0]>=10?[['Pontos salvos em posição perdida',Math.round(kept(theirs))+'%',Math.round(kept(won))+'%']]:[])],'')+
  exampleList('Partidas que você salvou de posição perdida',f.salvas,x=>x.ponto===1?'vitória':'empate')+'<p class="soft">Desvantagem clara: 20% de chance ou menos, por dois lances seguidos. Posição perdida: 5%.</p>'
 bindExamples(box)
}
function drawPunish(f){
 const [[n,k],[m,j]]=f.castigo,box=$('statPunish'),a=shareOf(k,n),b=shareOf(j,m),z=proofOf([k,n],[j,m])
 if(n<20)return box.remove()
 box.innerHTML='<h2>Castigo dos erros do adversário</h2><p>Quando eles erram, você aproveita '+Math.round(a)+' em cada cem vezes. '+(Math.abs(z)<2?'É o mesmo que eles fazem com os seus erros.':z>0?'Eles aproveitam menos os seus: '+Math.round(b)+'.':'Eles aproveitam mais os seus: '+Math.round(b)+'.')+'</p>'+
  sheet([['Erros do outro lado',count(n),count(m)],['Aproveitados',Math.round(a)+'%',Math.round(b)+'%']],'')+exampleList('Presentes que passaram',f.solto,x=>'lance '+Math.ceil(x.meio/2)+', custou '+x.custo+' pontos')+
  '<p class="soft">Erro: perder dez pontos ou mais de chance de vitória. Aproveitar é responder perdendo menos de cinco.</p>'
 bindExamples(box)
}
function drawChain(f){
 const [c,e]=f.sequencia,box=$('statChain'),after=x=>shareOf(x[1],x[0]),calm=x=>shareOf(x[3],x[2]),z=proofOf([c[1],c[0]],[e[1],e[0]])
 if(c[0]<30)return box.remove()
 box.innerHTML='<h2>Um erro puxa outro?</h2><p>Nos três lances depois de um erro, você erra '+decimal(after(c))+' vezes em cada cem. No resto da partida, '+decimal(calm(c))+'. '+(Math.abs(z)<2?'Com os adversários é igual, então faz parte do jogo: a posição fica mais difícil para todo mundo.':z>0?'Os adversários se recompõem melhor: '+decimal(after(e))+'.':'Você se recompõe melhor do que os adversários, que erram '+decimal(after(e))+'.')+'</p>'+
  sheet([['Erros logo depois de um erro',decimal(after(c)),decimal(after(e))],['Erros no resto da partida',decimal(calm(c)),decimal(calm(e))]])+'<p class="soft">Só posições ainda em disputa, entre 20% e 80% de chance. Depois de um erro, respire e olhe a posição como se fosse nova.</p>'
}
function drawOnly(f){
 const [[n,k],[m,j]]=f.unico,box=$('statOnly'),a=shareOf(k,n),b=shareOf(j,m),z=proofOf([k,n],[j,m])
 if(n<20)return box.remove()
 box.innerHTML='<h2>Quando só um lance serve</h2><p>Em '+count(n)+' posições havia um único lance bom. Você o achou '+Math.round(a)+' em cada cem vezes'+(Math.abs(z)<2?', como os seus adversários.':z>0?'; os adversários, '+Math.round(b)+'.':'; os adversários acham mais: '+Math.round(b)+'.')+'</p>'+
  sheet([['Posições de lance único',count(n),count(m)],['Achou o lance',Math.round(a)+'%',Math.round(b)+'%']],'')+exampleList('Lances únicos que você não viu',f.perdido,x=>'lance '+Math.ceil(x.meio/2)+', custou '+x.custo+' pontos')+
  '<p class="soft">Lance único: o segundo melhor custaria 15 pontos ou mais. Retomar uma peça na mesma casa não conta. Medido em '+count(f.contadas)+' partidas com os três melhores lances contados.</p>'
 bindExamples(box)
}

// --- Os mesmos números em tabela ---
function drawMonths(list){
 const m=new Map();for(const p of list){const k=(p.data||'').slice(0,7);if(k)m.has(k)?m.get(k).push(p):m.set(k,[p])}
 const mean=(l,f)=>{const k=l.map(f).filter(x=>x);return k.length?count(Math.round(k.reduce((a,x)=>a+x,0)/k.length)):'—'},idx=(l,k)=>{const v=phaseIndex(l.filter(p=>p.fases).reduce((a,p)=>[a[0]+p.fases[k][0],a[1]+p.fases[k][1]],[0,0]));return v==null?'—':Math.round(v)}
 $('statMonths').innerHTML='<details><summary>Mês a mês, em tabela</summary><div class="scrollX"><table class="openTable months"><thead><tr><th>Mês</th><th>Partidas</th><th>Pontos</th><th>Esperado</th><th>Seu rating</th><th>Adversários</th>'+phaseNames[crazyMine()].map(n=>'<th>'+n+'</th>').join('')+'</tr></thead><tbody>'+[...m].map(([k,l])=>{const e=expected(l);return '<tr><td>'+k.split('.').reverse().join('/')+'</td><td>'+count(l.length)+'</td><td>'+Math.round(scoreOf(l))+'%</td><td>'+(e==null?'—':Math.round(e)+'%')+'</td><td>'+mean(l,p=>p.meu)+'</td><td>'+mean(l,p=>p.rival)+'</td>'+[0,1,2].map(i=>'<td>'+idx(l,i)+'</td>').join('')+'</tr>'}).join('')+'</tbody></table></div></details>'
}
