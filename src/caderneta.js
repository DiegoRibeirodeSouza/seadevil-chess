// Diário do enxadrista: a página, com um dia atrás do outro, e o painel para anotar sem sair do tabuleiro.
// A pessoa escreve quando quer. As aulas do professor entram sozinhas, se ela deixar. O programa conta o que foi feito em cada dia.
const diary={dias:[],mais:false,busca:'',autor:'',com:false,dia:'',mes:'',edit:0,open:new Set(),marcas:{},jogou:[],ajustes:{},hoje:''}
const moods={confiante:'Confiante',tranquilo:'Tranquilo',cansado:'Cansado',apressado:'Apressado',irritado:'Irritado'}
const gameAsks=['O que eu planejei','Onde eu me perdi','O que levo desta partida']
const diaryBoards=()=>cfg.diaryBoards!==false
const noGame=()=>live||locked||puzzle||drill||deck||ending||quiz||trial||inAula()
// A partida aberta, com os lances: a anotação volta ao mesmo lugar mesmo que a partida não esteja numa base.
function diaryGame(){
 if(noGame())return null
 const line=lineFrom(path[0]),tags=path[0].headers||{},name=k=>tags[k]&&tags[k]!=='?'?tags[k]:''
 if(line.length<2)return null
 return {inicial:base,lances:line.slice(1).map(n=>n.m),meio:lastCommon(),virado:flip,brancas:name('White'),pretas:name('Black'),data:(name('UTCDate')||name('Date')).replace(/\?/g,''),resultado:name('Result'),nome:gameName||''}
}
function diaryBoard(){
 if(live||locked)return null
 const i=noGame()?null:lastCommon()
 return {fen:g.fen(),ultimo:path[at].m||'',virado:flip,meio:i,linha:i==null?[]:path.slice(i+1,at+1).map(n=>n.m),rotulo:at&&path[at].san?plyLabel(at)+' '+local(path[at].san):'Posição inicial',legenda:'',setas:[]}
}
const diaryContext=()=>({partida:diaryGame(),quadros:[diaryBoard()].filter(Boolean)})
const sameGame=(a,b)=>!!a&&!!b&&a.inicial===b.inicial&&a.lances.join()===b.lances.join()
const playersOf=p=>p.brancas||p.pretas?(p.brancas||'?')+' × '+(p.pretas||'?'):p.nome||'Partida no tabuleiro'
const boardMarks=q=>{
 const at2=s=>{const [x,y]=xy(s);return q.virado===flip?[x,y]:[7-x,7-y]},mid=s=>at2(s).map(v=>v*100+50)
 return '<svg class="nextArrow" viewBox="0 0 800 800" aria-hidden="true">'+[['fortes','#4fb286'],['fracas','#ff6b5c']].flatMap(([k,c])=>(q[k]||[]).map(s=>{const [x,y]=at2(s);return '<rect x="'+(x*100+3)+'" y="'+(y*100+3)+'" width="94" height="94" rx="8" fill="'+c+'" fill-opacity=".34" stroke="'+c+'" stroke-width="5"/>'})).join('')+
  (q.setas||[]).map(s=>{
   const [x,y]=mid(s.slice(0,2));if(s.length===2)return '<circle cx="'+x+'" cy="'+y+'" r="43" fill="none" stroke="#f6be68" stroke-width="8"/>'
   const [u,v]=mid(s.slice(2,4)),a=Math.atan2(v-y,u-x),tip=(d,r)=>(u-r*Math.cos(a+d)).toFixed(0)+' '+(v-r*Math.sin(a+d)).toFixed(0)
   return '<path d="M'+x+' '+y+'L'+tip(0,34)+'" stroke="#f6be68" stroke-width="17" stroke-linecap="round" opacity=".9"/><path d="M'+u+' '+v+'L'+tip(.45,52)+'L'+tip(-.45,52)+'z" fill="#f6be68" opacity=".9"/>'
  }).join('')+'</svg>'
}
function diaryMini(q){try{return miniBoard(new Chess(q.fen),q.ultimo||'',q.virado)+boardMarks(q)}catch{return ''}}
// Abre a partida da anotação no lance guardado, com a variante, se houver. Sem partida, abre só a posição.
function openNote(n,q){
 if(busyLive())return
 const p=n.partida
 try{
  if(!p||q&&q.meio==null)setup(q.fen,[],{gameName:n.titulo||'Do diário',flip:q.virado})
  else{
   setup(p.inicial,p.lances.map(obj),{gameName:p.nome||playersOf(p),flip:q?q.virado:p.virado})
   path[0].headers={...(path[0].headers||{}),...Object.fromEntries([['White',p.brancas],['Black',p.pretas],['Date',p.data],['Result',p.resultado]].filter(([,v])=>v))}
   go(Math.min(q?q.meio:p.meio,path.length-1));recallReview()
   if(q?.linha?.length){const to=at+q.linha.length;addPV(q.linha);nav(to)}
  }
  closePage();remember();render();think()
 }catch(e){say('Não foi possível abrir esta posição.')}
}

// --- O formulário, igual na página e no painel ---
const emptyNote=()=>({titulo:'',texto:'',minha:'',humor:'',particular:false,partida:null,quadros:[],falas:[]})
const written=d=>[d.titulo,d.texto,d.minha,d.humor,...d.falas.map(f=>f.r)].some(x=>x&&x.trim())||d.quadros.length>0
function diaryForm(box,d,{desk=false,done,cancel,keep}){
 const teacher=d.autor==='professor',answer=q=>d.falas.find(f=>f.p===q)?.r||''
 const area=(k,label,hint,rows)=>'<label class="diaryField"><span'+(label?'':' class="soft"')+'>'+(label||hint)+'</span><textarea data-f="'+k+'" rows="'+rows+'" maxlength="20000"'+(label?' placeholder="'+hint+'"':'')+'>'+esc(d[k]||'')+'</textarea></label>'
 function draw(){
  box.innerHTML='<form class="diaryForm"><input data-f="titulo" maxlength="160" autocomplete="off" placeholder="Título, se quiser" aria-label="Título" value="'+esc(d.titulo||'')+'">'+
   (teacher?(d.texto?area('texto','Texto do professor','',6):'')+area('minha','Sua observação','O que você achou desta aula?',4):'<textarea data-f="texto" rows="'+(desk?6:4)+'" maxlength="20000" placeholder="Escreva o que quiser lembrar" aria-label="Anotação">'+esc(d.texto||'')+'</textarea>')+
   (!teacher&&d.partida?'<details'+(d.falas.length?' open':'')+'><summary>Três perguntas sobre a partida</summary>'+gameAsks.map((q,i)=>'<label class="diaryField"><span>'+q+'</span><textarea data-q="'+i+'" rows="2" maxlength="4000">'+esc(answer(q))+'</textarea></label>').join('')+'</details>':'')+
   (teacher?'':'<div class="diaryMood" role="group" aria-label="Como você estava"><span>Como você estava</span><div class="chips">'+Object.entries(moods).map(([k,t])=>'<button type="button" data-mood="'+k+'" aria-pressed="'+(d.humor===k)+'">'+t+'</button>').join('')+'</div></div>')+
   (d.quadros.length?'<div class="diaryBoards small">'+d.quadros.map((q,i)=>'<figure><div class="mini">'+diaryMini(q)+'</div><figcaption>'+esc(q.rotulo)+'<button type="button" data-drop="'+i+'" title="Tirar este tabuleiro" aria-label="Tirar este tabuleiro">'+icon('X')+'</button></figcaption></figure>').join('')+'</div>':'')+
   (d.partida?'<p class="diaryGame">'+icon('Swords')+'<span>'+esc(playersOf(d.partida))+'</span><button type="button" data-loose title="Não ligar esta anotação à partida" aria-label="Não ligar esta anotação à partida">'+icon('X')+'</button></p>':'')+
   '<label class="check"><input type="checkbox" data-private'+(d.particular?' checked':'')+'> Particular: o professor nunca lê</label>'+
   '<div class="row">'+(desk?'<button type="button" class="secondary" data-board>'+icon('Plus')+'Pôr este tabuleiro</button>':'')+'<button class="primary">Guardar</button>'+(cancel?'<button type="button" class="secondary" data-cancel>Cancelar</button>':'')+'</div><p class="bad" role="alert"></p></form>'
  for(const x of box.querySelectorAll('[data-f]'))x.oninput=()=>{d[x.dataset.f]=x.value;keep?.()}
  for(const x of box.querySelectorAll('[data-q]'))x.oninput=()=>{const q=gameAsks[+x.dataset.q];d.falas=gameAsks.map(p=>({p,r:p===q?x.value:answer(p)})).filter(f=>f.r.trim());keep?.()}
  for(const x of box.querySelectorAll('[data-mood]'))x.onclick=()=>{d.humor=d.humor===x.dataset.mood?'':x.dataset.mood;for(const y of box.querySelectorAll('[data-mood]'))y.setAttribute('aria-pressed',y.dataset.mood===d.humor);keep?.()}
  for(const x of box.querySelectorAll('[data-drop]'))x.onclick=()=>{d.quadros.splice(+x.dataset.drop,1);keep?.();draw()}
  const on=(s,f)=>{const x=box.querySelector(s);if(x)x.onclick=f}
  on('[data-loose]',()=>{d.partida=null;d.falas=teacher?d.falas:[];keep?.();draw()})
  on('[data-private]',e=>{d.particular=e.target.checked;keep?.()})
  on('[data-cancel]',()=>cancel())
  on('[data-board]',()=>{
   const q=diaryBoard(),here=diaryGame();if(!q)return
   if(d.quadros.length>=20)return say('São no máximo 20 tabuleiros por anotação.')
   if(!d.partida&&here)d.partida=here
   // Tabuleiro de outra partida entra como posição solta, para não voltar ao lance errado.
   if(!sameGame(d.partida,here)){q.meio=null;q.linha=[]}
   d.quadros.push(q);keep?.();draw()
  })
  const form=box.querySelector('form')
  form.onkeydown=e=>{e.stopPropagation();if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();form.requestSubmit()}else if(e.key==='Escape'&&cancel)cancel()}
  form.onsubmit=async e=>{
   e.preventDefault()
   const go2=form.querySelector('.primary');go2.disabled=true
   try{const n=await ask('diario-guardar',d);await done(n)}catch(x){if(form.isConnected){form.querySelector('.bad').textContent=x.message;go2.disabled=false}}
  }
 }
 draw()
}

// --- O painel ao lado do tabuleiro ---
let deskNote=null
const keepDraft=()=>put('rascunho-diario',deskNote&&written(deskNote)?deskNote:null)
function deskDiary(){
 // Um rascunho de outro dia ou de outra partida continua aqui até ser guardado.
 deskNote??=get('rascunho-diario',null)
 const here=diaryGame()
 if(!deskNote||!written(deskNote))deskNote={...emptyNote(),partida:here}
 $('diaryOther').hidden=!written(deskNote)||sameGame(deskNote.partida,here)||!deskNote.partida
 $('diaryOther').textContent=deskNote.partida?'Rascunho da partida '+playersOf(deskNote.partida):''
 diaryForm($('diaryForm'),deskNote,{desk:true,keep:keepDraft,done:()=>{deskNote=null;keepDraft();deskDiary();say('Guardado no diário.')}})
}
function noteToDiary(){
 if(!dados)return
 if(busyLive())return
 closeModal();closePage()
 if(pane!=='diary')showPane('diary')
 $('diaryForm').querySelector('textarea')?.focus()
}
$('diaryBtn').hidden=$('diaryRail').hidden=!dados
$('diaryBtn').onclick=()=>pane==='diary'?closePane():noteToDiary()
$('diaryClose').onclick=()=>closePane()
$('diaryPage').onclick=()=>openDiary()
$('diaryRail').onclick=()=>openDiary()
$('overDiary').onclick=noteToDiary

// --- A página ---
let diaryTicket=0
async function openDiary(){
 if(busyLive())return
 if(!dados)return say('O diário funciona no Seadevil instalado.')
 page('diario','Diário','<div class="diaryCols"><div><section class="panel" id="diaryNew"></section><div class="diaryTools"><input type="search" id="diaryFind" maxlength="120" placeholder="Procurar no diário" aria-label="Procurar no diário" value="'+esc(diary.busca)+'"><div class="chips" id="diaryWho"></div><label class="check"><input type="checkbox" id="diaryShow"'+(diaryBoards()?' checked':'')+'> Mostrar tabuleiros</label></div><div id="diaryDays"></div></div><div class="sideCol"><section class="panel" id="diaryMonth"></section><section class="panel" id="diaryTeacher"></section><section class="panel" id="diaryKeep"></section></div></div>',
  ()=>openDiary(),'<button class="secondary" id="diaryStart" data-i="ChevronLeft">Início</button>')
 $('diaryStart').onclick=()=>openStart()
 let wait=0
 $('diaryFind').oninput=()=>{clearTimeout(wait);wait=setTimeout(()=>{diary.busca=$('diaryFind')?.value.trim()||'';loadDiary()},220)}
 $('diaryShow').onchange=()=>{cfg.diaryBoards=$('diaryShow').checked;put('cfg',cfg);drawDays()}
 newNote();await loadDiary()
}
let pageNote=null
function newNote(){
 const box=$('diaryNew')
 if(!pageNote){
  box.innerHTML='<button class="diaryStart" id="diaryWrite">Como foi o xadrez hoje?</button>'
  $('diaryWrite').onclick=()=>{pageNote=emptyNote();newNote();box.querySelector('[data-f=texto]').focus()}
  return
 }
 diaryForm(box,pageNote,{cancel:()=>{pageNote=null;newNote()},done:async()=>{pageNote=null;newNote();await loadDiary();say('Guardado no diário.')}})
}
const filtering=()=>!!(diary.busca||diary.autor||diary.com)
async function loadDiary(more=false){
 const mine=++diaryTicket,after=d=>{const x=new Date(d+'T12:00');x.setDate(x.getDate()+1);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')}
 try{
  const d=await ask('diario',{antes:more?diary.dias.at(-1).dia:diary.dia?after(diary.dia):'',busca:diary.busca,autor:diary.autor,com_partida:diary.com})
  if(mine!==diaryTicket||view!=='diario')return
  Object.assign(diary,{...d,dias:more?diary.dias.concat(d.dias):d.dias})
  diary.mes=diary.mes||(diary.dia||d.hoje).slice(0,7)
  drawWho();drawDays();drawMonth();drawTeacher();drawKeep()
 }catch(e){if(mine===diaryTicket&&$('diaryDays'))$('diaryDays').innerHTML='<p class="bad">'+esc(e.message)+'</p>'}
}
function drawWho(){
 const box=$('diaryWho'),now=diary.com?'com':diary.autor
 box.innerHTML=[['','Tudo'],['pessoa','Minhas'],['professor','Do professor'],['com','Com partida']].map(([v,n])=>'<button data-v="'+v+'" aria-pressed="'+(v===now)+'">'+n+'</button>').join('')
 for(const x of box.children)x.onclick=()=>{const v=x.dataset.v;diary.com=v==='com';diary.autor=v==='com'?'':v;loadDiary()}
}
const plural=(n,one,many)=>count(n)+' '+(n===1?one:many)
function dayLine(d){
 const out=d.partidas.map(p=>{
  const kind=p.variante?'de crazyhouse':{bullet:'bullet',blitz:'blitz'}[p.ritmo]||{rapida:p.n===1?'rápida':'rápidas',classica:p.n===1?'clássica':'clássicas',correspondencia:'por correspondência'}[p.ritmo]||''
  const marks=[p.v?plural(p.v,'vitória','vitórias'):'',p.e?plural(p.e,'empate','empates'):'',p.d?plural(p.d,'derrota','derrotas'):''].filter(Boolean).join(', ')
  return '<b>'+plural(p.n,'partida','partidas')+' '+kind+'</b>: '+marks+(p.rating==null?'':', rating '+(p.rating>0?'+':p.rating<0?'−':'')+Math.abs(p.rating))
 })
 const did={tatica:['tática','táticas'],corrida:['tática em corrida','táticas em corrida'],repertorio:['lance do repertório','lances do repertório'],erros:['erro revisto','erros revistos'],final:['final treinado','finais treinados'],coordenadas:['rodada de coordenadas','rodadas de coordenadas'],encontro:['posição do dia','posições do dia'],analise:['partida analisada','partidas analisadas'],partida:['partida contra a máquina','partidas contra a máquina']}
 const work=Object.entries(did).filter(([k])=>d.treino[k]?.[0]).map(([k,[one,many]])=>plural(d.treino[k][0],one,many)+(k==='tatica'?' ('+plural(d.treino[k][1],'certa','certas')+')':''))
 if(work.length)out.push('Treino: '+work.join(', '))
 return out.length?'<div class="dayLine">'+out.map(x=>'<p>'+x+'.</p>').join('')+'</div>':''
}
const longDay=d=>{const s=new Date(d+'T12:00').toLocaleDateString(lingua,{weekday:'long',day:'numeric',month:'long',...(d.slice(0,4)===diary.hoje.slice(0,4)?{}:{year:'numeric'})});return s[0].toUpperCase()+s.slice(1)}
const kindOf=n=>n.autor==='pessoa'?'Você':'Professor'+({aula:' · aula',apresentacao:' · apresentação da partida',conversa:' · conversa'}[n.tipo]||'')
function noteHTML(n){
 const teacher=n.autor==='professor',boards=diaryBoards()&&n.quadros.length,open=diary.open.has(n.id),scenes=n.tipo==='apresentacao'
 const figure=(q,i)=>'<figure><button class="open" data-q="'+i+'" title="Abrir no tabuleiro"><div class="mini">'+diaryMini(q)+'</div></button><figcaption>'+(q.rotulo?'<b>'+esc(q.rotulo)+'</b>':'')+(q.legenda?'<span>'+esc(q.legenda)+'</span>':'')+'</figcaption></figure>'
 const talk=l=>l.map(f=>teacher?'<div class="talkMsg pessoa"><p>'+esc(f.p).replace(/\n/g,'<br>')+'</p></div><div class="talkMsg professor">'+tutorText(f.r)+'</div>':'<dt>'+esc(f.p)+'</dt><dd>'+esc(f.r).replace(/\n/g,'<br>')+'</dd>').join('')
 let body=n.texto?'<div class="noteText">'+tutorText(n.texto)+'</div>':''
 if(n.falas.length)body+=teacher?(open?'<div class="talk">'+talk(n.falas)+'</div>':'<div class="noteText peek">'+tutorText(n.falas[0].r)+'</div>'):'<dl>'+talk(n.falas)+'</dl>'
 if(scenes&&!diaryBoards())body+='<ol class="scenes">'+n.quadros.slice(0,open?60:2).map(q=>'<li>'+esc(q.legenda)+'</li>').join('')+'</ol>'
 if(boards)body+='<div class="diaryBoards'+(scenes?' wide':'')+'">'+n.quadros.slice(0,open?60:scenes?3:4).map(figure).join('')+'</div>'
 const rest=n.tipo==='conversa'?plural(n.falas.length,'pergunta','perguntas'):scenes?plural(n.quadros.length,'cena','cenas'):n.quadros.length>4&&boards?plural(n.quadros.length,'tabuleiro','tabuleiros'):'',folds=n.tipo==='conversa'||(scenes?n.quadros.length>(boards?3:2):!!rest)
 return '<article class="panel note '+n.autor+'" data-id="'+n.id+'"><header><span>'+icon(teacher?'BrainCircuit':'Pencil')+kindOf(n)+'</span><small>'+n.criado.slice(11)+(n.humor?' · '+moods[n.humor].toLowerCase():'')+(n.particular?' · particular':'')+'</small><div><button data-edit title="'+(teacher?'Mudar ou acrescentar uma observação':'Mudar')+'" aria-label="Mudar esta anotação">'+icon('Pencil')+'</button><button data-del title="Apagar" aria-label="Apagar esta anotação">'+icon('Trash2')+'</button></div></header>'+
  (n.titulo?'<h3>'+esc(n.titulo)+'</h3>':'')+body+(n.minha?'<div class="mineToo"><small>Sua observação</small>'+tutorText(n.minha)+'</div>':'')+
  (n.partida||folds?'<footer>'+(folds?'<button class="secondary" data-more>'+(open?'Mostrar menos':n.tipo==='conversa'?'Ver a conversa · '+rest:'Ver tudo · '+rest)+'</button>':'')+(n.partida?'<button class="secondary" data-game>'+icon('Swords')+esc(playersOf(n.partida))+'</button>':'')+'</footer>':'')+'</article>'
}
// A roda do mouse passa os lances no próprio tabuleiro da anotação. O clique abre a partida no lance que está à vista.
function walkNote(el,n,q){
 const p=n.partida,extra=q.linha||[],line=p&&q.meio!=null?extra.length?p.lances.slice(0,q.meio).concat(extra):p.lances:null
 const start=line?q.meio+extra.length:0
 let i=start,seen=null
 el.onclick=()=>openNote(n,i===start?q:{...q,meio:Math.min(i,extra.length?q.meio:i),linha:extra.slice(0,Math.max(0,i-q.meio))})
 if(!line||start>line.length)return
 const label=el.parentNode.querySelector('figcaption b')||el.parentNode.querySelector('figcaption').appendChild(document.createElement('b'))
 el.title='Abrir no tabuleiro. A roda do mouse passa os lances.'
 rollOver(el,d=>{
  if(!seen)try{const b=new Chess(p.inicial);seen=[{b:new Chess(b.fen()),t:'Posição inicial',s:''}];for(const m of line){const c=b.turn(),k=b.fen().split(' ')[5],r=b.move(obj(m));seen.push({b:new Chess(b.fen()),t:k+(c==='w'?'. ':'... ')+local(r.san),s:r.san,m})}}catch{seen=[]}
  const to=i+d,x=seen[to];if(!x)return
  i=to
  el.querySelector('.mini').innerHTML=i===start?diaryMini(q):miniBoard(x.b,x.m||'',q.virado)
  label.textContent=i===start&&q.rotulo||x.t
  d>0?moveSound(x.s):sound('move')
 })
}
function drawDays(){
 const box=$('diaryDays');if(!box)return
 box.innerHTML=(filtering()?'<p class="soft" role="status">'+(diary.achadas?plural(diary.achadas,'anotação encontrada','anotações encontradas'):'Nenhuma anotação encontrada.')+'</p>':diary.dia?'<p class="soft">Até '+longDay(diary.dia).toLowerCase()+'. <button class="link" id="diaryNow">Voltar para hoje</button></p>':'')+
  (diary.dias.length?diary.dias.map(d=>'<section class="day" id="day-'+d.dia+'"><h2>'+(d.dia===diary.hoje?'Hoje':longDay(d.dia))+'</h2>'+dayLine(d)+d.notas.map(noteHTML).join('')+'</section>').join(''):filtering()?'':'<p class="soft">O seu diário começa hoje. O que você jogar e treinar também aparece aqui.</p>')+
  (diary.mais?'<button class="secondary" id="diaryMore">Ver dias anteriores</button>':'')
 if($('diaryMore'))$('diaryMore').onclick=()=>loadDiary(true)
 if($('diaryNow'))$('diaryNow').onclick=()=>{diary.dia=diary.mes='';loadDiary()}
 const all=diary.dias.flatMap(d=>d.notas)
 for(const el of box.querySelectorAll('.note')){
  const n=all.find(x=>x.id===+el.dataset.id),on=(s,f)=>{const x=el.querySelector(s);if(x)x.onclick=()=>f(x)}
  on('[data-more]',()=>{diary.open.has(n.id)?diary.open.delete(n.id):diary.open.add(n.id);drawDays()})
  on('[data-game]',()=>openNote(n,null))
  on('[data-edit]',()=>{const again=()=>drawDays();diaryForm(el,JSON.parse(JSON.stringify(n)),{cancel:again,done:async()=>{await loadDiary();say('Anotação mudada.')}});el.querySelector('textarea').focus()})
  on('[data-del]',x=>{
   if(x.dataset.sure)return ask('diario-apagar',{id:n.id}).then(()=>{say('Anotação apagada.');return loadDiary()}).catch(e=>say(e.message))
   x.dataset.sure=1;x.classList.add('sure');x.textContent='Apagar mesmo?'
   setTimeout(()=>{if(x.isConnected){delete x.dataset.sure;x.classList.remove('sure');x.innerHTML=icon('Trash2')}},4000)
  })
  for(const x of el.querySelectorAll('[data-q]'))walkNote(x,n,n.quadros[+x.dataset.q])
 }
}
function drawMonth(){
 const box=$('diaryMonth'),[y,m]=diary.mes.split('-').map(Number),first=new Date(y,m-1,1),days=new Date(y,m,0).getDate(),played=new Set(diary.jogou),names=[...'DSTQQSS']
 const move=k=>{const d=new Date(y,m-1+k,1);diary.mes=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0');drawMonth()},title=first.toLocaleDateString(lingua,{month:'long',year:'numeric'})
 box.innerHTML='<div class="monthHead"><button id="monthBack" title="Mês anterior" aria-label="Mês anterior">'+icon('ChevronLeft')+'</button><b>'+title[0].toUpperCase()+title.slice(1)+'</b><button id="monthOn" title="Mês seguinte" aria-label="Mês seguinte"'+(diary.mes>=diary.hoje.slice(0,7)?' disabled':'')+'>'+icon('ChevronRight')+'</button></div>'+
  '<div class="month">'+names.map(x=>'<i aria-hidden="true">'+x+'</i>').join('')+'<span></span>'.repeat(first.getDay())+Array.from({length:days},(_,i)=>{
   const d=diary.mes+'-'+String(i+1).padStart(2,'0'),mark=diary.marcas[d]||'',any=mark||played.has(d),tip=[mark.includes('pe')||mark?'com anotação':'',played.has(d)?'com partidas':''].filter(Boolean).join(', ')
   return '<button data-day="'+d+'"'+(any?'':' disabled')+(d===(diary.dia||diary.hoje)?' aria-current="date"':'')+' class="'+(mark?'noted ':'')+(played.has(d)?'played':'')+'" title="'+longDay(d)+(tip?': '+tip:'')+'">'+(i+1)+'</button>'
  }).join('')+'</div><p class="soft"><i class="dot noted"></i>Com anotação <i class="dot played"></i>Só partidas</p>'
 $('monthBack').onclick=()=>move(-1);$('monthOn').onclick=()=>move(1)
 for(const x of box.querySelectorAll('[data-day]'))x.onclick=async()=>{diary.dia=x.dataset.day===diary.hoje?'':x.dataset.day;diary.busca=diary.autor='';diary.com=false;$('diaryFind').value='';await loadDiary();$('diaryDays')?.scrollIntoView?.({block:'start'})}
}
function drawTeacher(){
 const box=$('diaryTeacher'),a=diary.ajustes,row=(k,name,text)=>'<div class="toggleRow"><div><b id="tg-'+k+'">'+name+'</b><small>'+text+'</small></div><button class="switch" role="switch" aria-checked="'+!!a[k]+'" aria-labelledby="tg-'+k+'" data-k="'+k+'"></button></div>'
 box.innerHTML='<h2>Professor no diário</h2>'+row('escreve','Guardar as aulas dele',a.escreve?'As conversas, apresentações e lições dele entram aqui sozinhas.':'Desligado: nada do que ele ensina entra no diário.')+
  row('le','Deixar que ele leia',a.le?'Ele lê o diário para retomar de onde vocês pararam. O que ele lê vai para o serviço de IA dele. As anotações particulares ficam de fora.':'Desligado: ele não vê nada do que está escrito aqui.')
 for(const x of box.querySelectorAll('[data-k]'))x.onclick=async()=>{try{diary.ajustes=await ask('diario-ajuste',{qual:x.dataset.k,ligado:!a[x.dataset.k]});drawTeacher();$('diaryTeacher').querySelector('[data-k='+x.dataset.k+']').focus()}catch(e){say(e.message)}}
}
function drawKeep(){
 $('diaryKeep').innerHTML='<h2>Guardar uma cópia</h2><p>'+(diary.total?plural(diary.total,'anotação','anotações')+' no diário. ':'')+'Ele fica só neste computador e entra na cópia completa do menu Arquivo.</p><button class="secondary" id="diaryExport"'+(diary.total?'':' disabled')+'>'+icon('Download')+'Salvar em texto</button>'
 $('diaryExport').onclick=async()=>{
  try{
   const {notas}=await ask('diario-exportar'),out=['Diário do enxadrista',''];let last=''
   for(const n of notas){
    if(n.dia!==last){out.push('','=== '+longDay(n.dia)+' ===','');last=n.dia}
    out.push('['+n.criado.slice(11)+'] '+kindOf(n)+(n.humor?' ('+moods[n.humor].toLowerCase()+')':'')+(n.titulo?': '+n.titulo:''))
    if(n.partida)out.push('Partida: '+playersOf(n.partida)+(n.partida.data?', '+n.partida.data:''))
    if(n.texto)out.push(n.texto.replace(/\*\*/g,''))
    for(const f of n.falas)out.push('- '+f.p,'  '+f.r.replace(/\*\*/g,'').replace(/\n+/g,'\n  '))
    for(const q of n.quadros)out.push('* '+[q.rotulo,q.legenda].filter(Boolean).join(': ')+' ['+q.fen+']')
    if(n.minha)out.push('Minha observação: '+n.minha)
    out.push('')
   }
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([out.join('\n')+'\n'],{type:'text/plain'}));a.download='diario-do-enxadrista-'+diary.hoje+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
  }catch(e){say(e.message)}
 }
}

// --- O que o professor manda para o diário ---
const sceneBoard=s=>({fen:s.fen,ultimo:s.moves.at(-1)||'',virado:flip,meio:s.ply,linha:s.moves,rotulo:s.ply?plyLabel(s.ply)+' '+local(lineFrom(path[0])[s.ply].san):'',legenda:s.text,setas:s.arrows,fortes:s.strong,fracas:s.weak})
const presentLesson=lessons.apresentar
Object.assign(lessons,{
 apresentar(d){const r=presentLesson(d);return {...r,diario:{partida:diaryGame(),quadros:film.scenes.map(sceneBoard)}}},
 anotar(d){
  if(live||locked)throw Error(lockText)
  const quadros=(d.posicoes||[]).slice(0,6).map(p=>{
   const {b,made}=place(p),game=!noGame()&&!p.fen,i=game?p.meio_lance!=null?plyOf(p):lastCommon():null
   // Sem meio-lance, a posição é a da tela, que pode estar numa variante.
   const way=game&&p.meio_lance==null?path.slice(i+1,at+1).map(n=>n.m):[],line=[...way,...made.map(coord)],last=made.at(-1)
   return {fen:b.fen(),ultimo:line.at(-1)||(i?lineFrom(path[0])[i].m:''),virado:flip,meio:i,linha:game?line:[],rotulo:last?local(last.san):i?plyLabel(i)+' '+local(lineFrom(path[0])[i].san):'',legenda:String(p.legenda||'').slice(0,300),setas:squareList(p.setas,8)}
  })
  return {diario:{partida:diaryGame(),quadros}}
 }
})
