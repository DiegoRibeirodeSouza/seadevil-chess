// Parecer geral de um jogador e o exame de muitas partidas, com quantidade, nível e filtros.
const judged={ritmo:'',cor:'',meses:0}
const lasts=s=>s<90?Math.max(5,Math.round(s/5)*5)+' segundos':s<5400?Math.round(s/60)+' minutos':decimal(s/3600)+' horas'
const spans=[[0,'Todo o período'],[12,'12 meses'],[3,'3 meses']],sides=[['','As duas cores'],['w','Brancas'],['b','Pretas']]
const filtersOf=f=>Object.fromEntries(Object.entries(f).filter(([,v])=>v))
const menMoves=['Os lances de peão','Os lances de cavalo','Os lances de bispo','Os lances de torre','Os lances de dama','Os lances de rei'],menNames=['Peões','Cavalos','Bispos','Torres','Dama','Rei']
const slipNames={mate:['Mate','levou mate ou deixou passar um'],solta:['Peça solta','deixou material que podia ser tomado'],passou:['Material não tomado','havia uma peça para ganhar'],tatica:['Tática','perdeu material nos lances seguintes'],outro:['Plano ou cálculo longo','a posição piorou sem perda imediata']}
const groupChips=(name,key,items,now)=>'<div class="chips" role="group" aria-label="'+name+'">'+items.map(([v,s])=>'<button type="button" data-set="'+key+'" value="'+v+'" aria-pressed="'+(String(v)===String(now))+'">'+s+'</button>').join('')+'</div>'
const paceChips=now=>groupChips('Ritmo','ritmo',[['','Todos'],...Object.keys(pace).filter(k=>k===now||myGames?.some(p=>p.ritmo===k)).map(k=>[k,pace[k]])],now)
// Uma conclusão em uma frase, com os números em que se apoia.
function finding(a){
 const cost=decimal(a.eu)+' pontos cada, contra '+decimal(a.ele)+' dos adversários'
 return a.tipo==='fase'?phaseText[crazyMine()][a.onde]+': os lances custam '+cost+'.':
  a.tipo==='peca'?menMoves[a.onde]+' custam '+cost+'.':
  a.tipo==='apuro'?'Com pouco tempo no relógio, os lances custam '+cost+'.':
  a.tipo==='vantagem'?'Com vantagem clara, faz '+a.eu+'% dos pontos. Os adversários, na mesma situação, fazem '+a.ele+'%.':
  a.tipo==='relogio'?a.eu+' derrotas no tempo, contra '+a.ele+' vitórias assim.':
  (a.tipo==='cor'?'De '+cnl(a.onde):a.onde[1]+(ingles?' as ':' de ')+cnl(a.onde[0]))+': '+a.eu+'% dos pontos em '+count(a.partidas)+' partidas. O rating previa '+a.ele+'%.'
}
const basis=a=>['fase','peca','apuro'].includes(a.tipo)?count(a.lances)+' lances em '+count(a.partidas)+' partidas':a.tipo==='vantagem'?count(a.partidas)+' partidas com vantagem':''
const remedy=a=>a.tipo==='fase'&&!crazyMine()?[['Treinar o repertório','rep'],['Treinar tática','tactics'],['Treinar finais','endings']][a.onde]:a.tipo==='abertura'?['Estudar esta abertura','opening']:a.tipo==='relogio'||a.tipo==='apuro'?['Corrida contra o relógio','race']:a.tipo==='vantagem'?['Treinar finais','endings']:['Treinar meus erros','errors']
async function openVerdict(){
 if(busyLive())return
 let b,d
 try{b=await loadGames();if(!b)return openBases();d=await ask('parecer',{base:b.id,filtros:filtersOf(judged)})}catch(e){return say(e.message)}
 const own=account&&b.jogador.toLowerCase()===account.nome.toLowerCase()||b.site==='Gambito'
 page('parecer',own?'Seu parecer':'Parecer de '+esc(b.jogador),'<div id="task" hidden></div><div class="bad" id="baseErr" role="alert"></div><header class="mirrorHead">'+basePick('verdictBase',b,()=>{Object.assign(judged,{ritmo:'',cor:'',meses:0});openVerdict()})+paceChips(judged.ritmo)+groupChips('Período','meses',spans,judged.meses)+groupChips('Cor','cor',sides,judged.cor)+'</header><div id="verdictBox">'+verdictHTML(d,b)+'</div>',openVerdict,
  d.avaliadas?'<button class="secondary" id="verdictPrint" data-i="Download">Imprimir ou salvar em PDF</button>':'')
 decorate();drawTask()
 for(const x of $('pageBody').querySelectorAll('.mirrorHead [data-set]'))x.onclick=()=>{judged[x.dataset.set]=x.dataset.set==='meses'?+x.value:x.value;openVerdict()}
 for(const x of $('verdictBox').querySelectorAll('[data-exam]'))x.onclick=()=>openExam(b,{...judged})
 for(const x of $('verdictBox').querySelectorAll('[data-case]'))x.onclick=()=>{const [k,i,j]=x.dataset.case.split('-'),e=d[k][i].exemplos[j];openGame({base:b.id,id:e.id}).then(()=>{if(e.lance&&path[e.lance])go(e.lance)}).catch(x=>say(x.message))}
 for(const x of $('verdictBox').querySelectorAll('[data-fix]'))x.onclick=()=>{const a=d.fracos[+x.dataset.fix],what=remedy(a)[1];if(what==='opening')openXray(a.onde[0],a.onde[1]);else train(what)}
 for(const x of $('verdictBox').querySelectorAll('[data-xray]'))x.onclick=()=>{const o=d.aberturas[+x.dataset.xray];openXray(o.cor,o.nome)}
 if($('verdictPrint'))$('verdictPrint').onclick=()=>printVerdict(b,d)
}
function verdictWord(d){
 const gap=d.nota[0]-d.nota[1],size=Math.abs(gap)
 return size<1?'Joga com a mesma precisão dos adversários.':gap>0?size<4?'Joga com um pouco mais de precisão que os adversários.':'Joga com bem mais precisão que os adversários.':size<4?'Joga com um pouco menos de precisão que os adversários.':'Joga com bem menos precisão que os adversários.'
}
function verdictNotes(d){
 const out=[],rapid=d.niveis[1]
 if(d.avaliadas<30)out.push('São poucas partidas avaliadas. Com pelo menos 30 as conclusões começam a valer; com 100 ou mais, ficam firmes.')
 if(d.avaliadas<d.total*.6&&d.niveis[0]>d.avaliadas/2)out.push('A maior parte das avaliadas são as que alguém pediu para analisar no Lichess. Elas podem não representar o conjunto. O nível Rápido mede as outras.')
 if(rapid&&rapid<d.avaliadas)out.push('Há avaliações de níveis diferentes na mesma média. O Rápido costuma dar uns 2 pontos a menos que os outros.')
 return out
}
function verdictHTML(d,b){
 if(!d.total)return '<section class="panel"><p>Nenhuma partida com estes filtros.</p></section>'
 if(!d.avaliadas)return '<section class="panel welcome"><h2>Falta passar o motor pelas partidas</h2><p>'+count(d.total)+(d.total>1?' partidas esperam':' partida espera')+' a primeira avaliação. O nível Rápido mede a precisão em um ou dois segundos por partida.</p><button class="primary" data-exam data-job>Examinar partidas</button></section>'
 const kinds=['pelo Lichess','no Rápido','no Normal','no Profundo'],from=d.niveis.map((n,k)=>n?count(n)+' '+kinds[k]:'').filter(Boolean).join(', '),notes=verdictNotes(d),old=d.antes
 const list=(key,none)=>d[key].length?'<ol class="findings">'+d[key].map((a,i)=>'<li><p>'+esc(finding(a))+(basis(a)?'<small>'+basis(a)+'</small>':'')+'</p>'+(a.exemplos.length?'<div class="cases">'+a.exemplos.map((e,j)=>'<button data-case="'+key+'-'+i+'-'+j+'" title="'+dayOf(e.data)+(e.custo?' · custou '+e.custo+' pontos':'')+'">'+esc(e.contra)+(e.lance?' · lance '+Math.ceil(e.lance/2):'')+'</button>').join('')+'</div>':'')+(key==='fracos'?'<button class="secondary" data-fix="'+i+'">'+remedy(a)[0]+'</button>':'')+'</li>').join('')+'</ol>':'<p class="soft">'+none+'</p>'
 const slips=d.tipos.reduce((a,t)=>[a[0]+t[1],a[1]+t[2]],[0,0])
 return '<section class="panel headline"><div class="bigGrade"><b>'+Math.round(d.nota[0])+'%</b><span>de precisão média</span></div><div><h2>'+verdictWord(d)+'</h2><p>Os adversários das mesmas partidas tiveram '+Math.round(d.nota[1])+'%.'+(d.previsto!=null?' Fez '+d.pontos+'% dos pontos; o rating previa '+d.previsto+'%.':'')+'</p>'+
   (old?'<p>No parecer de '+dayOf(old.quando.replace(/-/g,'.'))+', com '+count(old.avaliadas)+' avaliadas, a precisão era de '+decimal(old.nota[0])+'%. Agora é de '+decimal(d.nota[0])+'%.</p>':'')+
   '<small>'+count(d.avaliadas)+' de '+count(d.total)+' partidas avaliadas: '+from+'. De '+dayOf(d.de)+' a '+dayOf(d.ate)+'.</small>'+notes.map(n=>'<small class="warn">'+n+'</small>').join('')+'</div><button class="'+(d.avaliadas<d.total*.6?'primary':'secondary')+'" data-exam data-job>Examinar mais partidas</button></section>'+
  '<div class="cards two"><section class="panel"><h3>Pontos fortes</h3>'+list('fortes','Nada se destaca com segurança acima dos adversários. Mais partidas avaliadas podem mostrar.')+'</section><section class="panel"><h3>Pontos fracos</h3>'+list('fracos','Nada se destaca com segurança abaixo dos adversários. Mais partidas avaliadas podem mostrar.')+'</section></div>'+
  '<div class="cards two"><section class="panel"><h3>Quanto cada lance custa</h3>'+versus([...phaseNames[crazyMine()].map((n,k)=>[n,d.fases[k]]),null,...menNames.map((n,k)=>[n,d.pecas[k]])],own2(b))+'<p class="soft">Pontos de chance de vitória perdidos por lance. Quanto menor, melhor.</p></section>'+
  '<section class="panel"><h3>Que erros são</h3>'+(slips[0]?'<div class="slips">'+d.tipos.filter(t=>t[1]||t[2]).map(([k,n,m])=>'<div><span><b>'+slipNames[k][0]+'</b><small>'+slipNames[k][1]+'</small></span><b>'+count(n)+'</b><small>'+count(m)+'</small></div>').join('')+'</div><p class="soft">Lances que custaram 10 pontos ou mais. À direita, os dos adversários.</p>':'<p class="soft">Nenhum lance custou 10 pontos ou mais.</p>')+'</section></div>'+
  (d.evolucao.length?'<section class="panel"><h3>Precisão ao longo do tempo</h3>'+evolutionChart(d.evolucao,own2(b))+'</section>':'')+
  (d.aberturas.length?'<section class="panel"><h3>Aberturas</h3><div class="scroller"><table class="opens"><thead><tr><th>Abertura</th><th>Partidas</th><th>Pontos</th><th title="Pontos que o rating dos dois previa">Previsto</th><th title="Chance de vitória ao sair da abertura, em média">No lance 10</th><th>No lance 15</th></tr></thead><tbody>'+d.aberturas.map((o,i)=>'<tr><td><button data-xray="'+i+'"><i class="pawnDot '+o.cor+'"></i>'+esc(o.nome)+'</button></td><td>'+o.n+'</td><td><b class="'+(o.previsto==null||o.n<12?'':o.pontos<=o.previsto-8?'bad':o.pontos>=o.previsto+8?'good':'')+'">'+o.pontos+'%</b></td><td>'+(o.previsto==null?'—':o.previsto+'%')+'</td>'+o.saida.map(s=>'<td>'+(s==null?'—':s+'%')+'</td>').join('')+'</tr>').join('')+'</tbody></table></div><p class="soft">Nos lances 10 e 15, a chance média de vitória segundo o motor, só nas partidas avaliadas. Clique numa abertura para ver onde ela desanda.</p></section>':'')
}
const own2=b=>[b.site==='Gambito'||account&&b.jogador.toLowerCase()===account.nome.toLowerCase()?'Você':esc(b.jogador),'Adversários']
const sideKey=names=>'<p class="sideKey"><span><i></i>'+names[0]+'</span><span><i></i>'+names[1]+'</span></p>'
function versus(rows,names){
 const top=Math.max(.01,...rows.filter(r=>r?.[1]).flatMap(r=>[r[1].eu,r[1].ele]))
 return sideKey(names)+'<div class="versus">'+rows.map(r=>!r?'<hr>':'<div'+(r[1]?' title="'+count(r[1].lances)+' lances em '+count(r[1].partidas)+' partidas"':'')+'><span>'+r[0]+'</span>'+(r[1]?'<span class="costBars"><i style="width:'+r[1].eu*100/top+'%"></i><i style="width:'+r[1].ele*100/top+'%"></i></span><b>'+decimal(r[1].eu)+'</b><small>'+decimal(r[1].ele)+'</small>':'<small class="few">poucos lances</small>')+'</div>').join('')+'</div>'
}
function evolutionChart(list,names){
 const all=list.flatMap(p=>[p.eu,p.ele]),lo=Math.floor((Math.min(...all)-1)/5)*5,hi=Math.min(100,Math.ceil((Math.max(...all)+1)/5)*5),x=i=>(i+.5)*100/list.length,y=v=>96-(v-lo)*92/(hi-lo)
 const line=k=>'<path class="'+k+'" d="M'+list.map((p,i)=>x(i).toFixed(2)+' '+y(p[k]).toFixed(2)).join('L')+'"/>'
 return sideKey(names)+'<div class="evolution" role="img" aria-label="Precisão média, de '+decimal(list[0].eu)+'% a '+decimal(list.at(-1).eu)+'%"><div class="axis"><span>'+hi+'%</span><span>'+lo+'%</span></div><div class="plot"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path class="rule" d="M0 4h100M0 96h100"/>'+line('ele')+line('eu')+'</svg>'+
  list.map((p,i)=>'<div class="stop" style="left:'+(i*100/list.length)+'%;width:'+100/list.length+'%" title="'+names[0]+' '+decimal(p.eu)+'%, adversários '+decimal(p.ele)+'% · '+p.n+' partidas, de '+dayOf(p.de)+' a '+dayOf(p.ate)+'"><i style="top:'+y(p.eu)+'%"></i><b style="top:'+y(p.eu)+'%"'+(p.eu<p.ele?' class="under"':'')+'>'+decimal(p.eu)+'</b><small>'+dayOf(p.ate).slice(3)+'</small></div>').join('')+'</div></div>'
}
// Quantas partidas examinar, quais e com que cuidado. O prazo aparece antes de começar.
async function openExam(b,start={}){
 const f={ritmo:'',cor:'',meses:0,...start},levels=[['Rápido','Só mede a precisão. Dá a visão geral de centenas de partidas.'],['Normal','Mede e confere cada erro importante, que entra no seu treino.'],['Profundo','O mesmo com quatro vezes mais cálculo. Para as partidas que mais pesam.']]
 if(!myGames)await loadGames().catch(()=>{})
 modal('Examinar partidas','<div class="exam"><div class="examFilters">'+paceChips(f.ritmo)+groupChips('Período','meses',spans,f.meses)+groupChips('Cor','cor',sides,f.cor)+'</div>'+options('examLevel','Nível',levels.map(l=>l[0]),0)+'<p class="soft" id="examWhat"></p><div class="examCount"><label>Quantas partidas<input id="examN" type="number" min="1" step="1" value="100"></label><button type="button" class="secondary" id="examAll">Todas</button></div><p id="examTime" role="status">Contando…</p><small class="warn" id="examLong" hidden>É um trabalho longo. Você pode parar quando quiser: cada partida pronta fica guardada, e a próxima vez continua dali.</small><div class="bad" id="err"></div><button class="primary" id="examGo" data-job>Examinar</button></div>')
 const box=$('dialogBody').querySelector('.exam');let plan=null,turn=0
 const show=()=>{
  if(!box.isConnected||!plan)return
  const k=+$('examLevel').value,p=plan.niveis[k+1],n=Math.max(0,Math.min(p.faltam,Math.floor(+$('examN').value)||0)),time=n*p.cada
  $('examWhat').textContent=levels[k][1]
  $('examTime').innerHTML=p.faltam?'<b>'+(n?count(n)+(n>1?' partidas':' partida')+', cerca de '+lasts(time):'Diga quantas partidas')+'</b><small>'+(p.faltam===1?'Falta 1 partida':'Faltam '+count(p.faltam)+' partidas')+' neste nível, das mais novas às antigas.</small>':'<b>Todas as '+count(plan.total)+' partidas deste filtro já passaram por este nível.</b>'
  $('examLong').hidden=time<1800;$('examGo').disabled=!n||!!task?.fase;$('examAll').disabled=!p.faltam;$('examN').max=p.faltam
 }
 const load=async()=>{const mine=++turn;try{const d=await ask('exame-previsao',{base:b.id,filtros:filtersOf(f)});if(mine===turn){plan=d;show()}}catch(e){if(box.isConnected)$('err').textContent=e.message}}
 for(const x of box.querySelectorAll('[data-set]'))x.onclick=()=>{f[x.dataset.set]=x.dataset.set==='meses'?+x.value:x.value;for(const y of box.querySelectorAll('[data-set="'+x.dataset.set+'"]'))y.setAttribute('aria-pressed',y===x);load()}
 $('examLevel').onchange=show;$('examN').oninput=show
 $('examAll').onclick=()=>{$('examN').value=plan.niveis[+$('examLevel').value+1].faltam;show()}
 $('examGo').onclick=()=>{
  const nivel=+$('examLevel').value+1,quantas=Math.floor(+$('examN').value)
  closeModal();run('examinar',{base:b.id,quantas,nivel,filtros:filtersOf(f)})
 }
 load()
}
function printVerdict(b,d){
 $('sheet')?.remove()
 const sheet=document.createElement('article'),names=own2(b);sheet.id='sheet'
 const rows=[...phaseNames[crazyMine()].map((n,k)=>[n,d.fases[k]]),...menNames.map((n,k)=>[n,d.pecas[k]])].filter(r=>r[1])
 const part=(title,key)=>d[key].length?'<h2>'+title+'</h2><ol>'+d[key].map(a=>'<li>'+esc(finding(a))+(a.exemplos.length?' <em>Exemplos: '+a.exemplos.map(e=>esc(e.contra)+', '+dayOf(e.data)+(e.lance?', lance '+Math.ceil(e.lance/2):'')).join('; ')+'.</em>':'')+'</li>').join('')+'</ol>':''
 sheet.className='verdictSheet'
 sheet.innerHTML='<header><h1>Parecer de '+esc(b.jogador)+'</h1><p>'+[pace[judged.ritmo]||'Todos os ritmos',sides.find(s=>s[0]===judged.cor)[1],dayOf(d.de)+' a '+dayOf(d.ate)].join(' · ')+'</p></header><p><b>'+decimal(d.nota[0])+'% de precisão média.</b> '+verdictWord(d)+' Eles tiveram '+decimal(d.nota[1])+'%. '+count(d.avaliadas)+' de '+count(d.total)+' partidas avaliadas.</p>'+verdictNotes(d).map(n=>'<p><em>'+n+'</em></p>').join('')+part('Pontos fortes','fortes')+part('Pontos fracos','fracos')+
  '<h2>Quanto cada lance custa</h2><table><tr><th></th><th>'+names[0]+'</th><th>'+names[1]+'</th></tr>'+rows.map(r=>'<tr><td>'+r[0]+'</td><td>'+decimal(r[1].eu)+'</td><td>'+decimal(r[1].ele)+'</td></tr>').join('')+'</table>'+
  '<h2>Aberturas</h2><table><tr><th>Abertura</th><th>Partidas</th><th>Pontos</th><th>Previsto</th></tr>'+d.aberturas.slice(0,14).map(o=>'<tr><td>'+esc(o.nome)+', '+cnl(o.cor)+'</td><td>'+o.n+'</td><td>'+o.pontos+'%</td><td>'+(o.previsto==null?'—':o.previsto+'%')+'</td></tr>').join('')+'</table><footer>Seadevil Chess</footer>'
 document.body.append(sheet);globalThis.addEventListener('afterprint',()=>sheet.remove(),{once:true});print()
}
