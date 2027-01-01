let movesHTML='',movesText='',seenTree=[],listed=[],parents=[]
// Diz se algo que aparece na notação mudou. Conferir é bem mais rápido que remontar.
function treeChanged(){
 const now=[power,base,hiding()&&path[at]],stack=[path[0]]
 while(stack.length){
  const n=stack.pop()
  now.push(n,n.best?.[0],n.kids.length,n.ev,n.note,n.nags,n.nags?.length,n.clk,n.bril)
  for(let i=n.kids.length;i--;)stack.push(n.kids[i])
 }
 const same=now.length===seenTree.length&&now.every((v,i)=>v===seenTree[i])
 seenTree=now
 return !same
}
// Vai a um lance da árvore. A sequência seguinte passa a ser a dele.
function jump(n){
 if(held())return
 const route=[n]
 for(let up=parents[listed.indexOf(n)];up&&up!==path[0];up=parents[listed.indexOf(up)])route.unshift(up)
 if(mode==='play'||trial||matchClock)return path[route.length]===n?nav(route.length):undefined
 haltDuel();stopAuto();cancelReview();path=[path[0],...route]
 while(path.at(-1).kids.length)path.push(path.at(-1).kids[0])
 const was=at
 go(route.length);stepSound(was)
}
$('moves').onclick=e=>{const n=listed[+e.target.closest('button')?.dataset.n];if(n)jump(n)}
// Linha principal em colunas. Variantes e comentários entram abaixo do lance, como em livro.
function notation(){
 listed=[];parents=[]
 // Na revisão guiada, os lances seguintes ficam escondidos até a resposta.
 // As variantes também somem, e o caminho mostrado é o escolhido, mesmo quando a pergunta está dentro de uma delas.
 const stop=hiding()&&path[at],next=new Map(stop?path.slice(0,at).map((n,i)=>[n,path[i+1]]):[])
 let [,color,,,,num]=base.split(' '),white=color==='w',parent=path[0],html='',open=false
 num=+num
 const move=(n,from,white,label='',cell=false)=>{
  listed.push(n);parents.push(from)
  const fault=power&&!symbols(n)?verdict(from,n,white)||(n.bril?4:0):0
  return '<button data-n="'+(listed.length-1)+'"'+(n.clk?' title="Relógio '+esc(n.clk)+'"':'')+'>'+label+local(n.san)+symbols(n)+(fault?'<em class="'+['','mild">?!','warn">?','bad">??','bril">!!'][fault]+'</em>':'')+
   (cell&&power&&n.ev!=null?'<small>'+scoreText(n.ev)+'</small>':'')+'</button>'
 }
 const said=s=>s?'<i>'+esc(s)+'</i> ':''
 const inline=(n,from,num,white,label)=>said(n.before?.join(' '))+move(n,from,white,label||white?num+(white?'. ':'… '):'')+' '+said(n.note)
 function follow(parent,num,white,label){
  let html=''
  while(parent.kids.length){
   const [main,...others]=parent.kids
   html+=inline(main,parent,num,white,label)+branches(parent,others,num,white)
   label=!!main.note||others.length>0
   if(!white)num++
   white=!white;parent=main
  }
  return html
 }
 function branches(parent,list,num,white){
  return list.map(n=>'<div class="var">'+inline(n,parent,num,white,true)+follow(n,white?num:num+1,!white,!!n.note)+'</div>').join('')
 }
 if(parent.note)html+='<div class="remark"><p>'+esc(parent.note)+'</p></div>'
 while(parent.kids.length&&parent!==stop){
  const [main,...others]=stop?[next.get(parent)]:parent.kids
  if(!open)html+='<div class="pair"><span>'+num+'</span>'+(white?'':'<span class="gap">…</span>')
  html+=move(main,parent,white,'',true)
  open=white
  if(main.note&&main!==stop||others.length){
   if(open)html+='<span class="gap">…</span>'
   html+='</div><div class="remark">'+(main.note?'<p>'+esc(main.note)+'</p>':'')+branches(parent,others,num,white)+'</div>'
   open=false
  }else if(!open)html+='</div>'
  if(!white)num++
  white=!white;parent=main
 }
 return html+(open?'</div>':'')
}
// Traz o lance atual ao meio da notação. Espera o próximo quadro, para medir a tela uma vez só por passo.
let following=0
function followMove(box,current){
 cancelAnimationFrame(following)
 following=requestAnimationFrame(()=>{
  if(!at||!current.isConnected)return
  const row=current.getBoundingClientRect(),area=box.getBoundingClientRect()
  box.scrollTop+=row.top-area.top-(area.height-row.height)/2
 })
}
function historyUI(){
 studyBar();quizUI();seriesUI();duelUI();trialUI();endingUI();liveUI();playUI();overUI();explorerUI()
 const [,code,name]=opening(),tags=path[0].headers||{}
 const event=[tags.Event,tags.Date?.replace(/\.\?\?/g,'').split('.').reverse().join('/'),tags.Result!=='*'&&tags.Result].filter(s=>s&&s!=='?'&&s!=='????').join(' · ')
 const kind=puzzle?'Exercício':deck?'Treino dos meus erros':quiz?quiz.kind==='rep'?'Repertório':'Tática':drill?.guided?'Revisão com perguntas':ending?'Final básico':trial?'Treino':live?live.over?live.mail?'Partida por correspondência':live.friend?'Partida com um amigo':'Lichess':'Boa partida':mode==='play'?'Partida · '+foeName()+(isCasa(base)||isMaia(rival)?'':' · '+(strength(level)>=TOP?'força máxima':strength(level))):gameName&&gameName!==tags.Event?gameName:event||'Estudo'
 $('opening').innerHTML='<b>'+esc(puzzle?.name||ending?.name||(liveOn()?live.mail?'Partida por correspondência':live.friend?'Partida com um amigo':'Partida no Lichess':quiz?.kind==='race'?'Corrida de táticas':quiz?.kind==='tactic'?'Exercício de tática':name))+'</b><small>'+esc([liveOn()||quiz?'':code,kind].filter(Boolean).join(' · '))+'</small>'
 if(treeChanged())movesText=notation()
 const h=movesText||'<div class="hint">'+(puzzle?'Jogue a solução no tabuleiro.':matchClock?'O relógio acompanha o lado da vez.':ending||quiz?'Faça o primeiro lance.':mode==='play'?live?'Os lances aparecem aqui.':'Partida sem relógio.':'Mova uma peça ou importe uma partida.')+'</div>'
 // A lista só é refeita quando muda. Andar pela partida troca apenas o destaque.
 const box=$('moves'),rebuilt=h!==movesHTML
 if(rebuilt)box.innerHTML=movesHTML=h
 const former=box.querySelector('.active'),current=box.querySelector('[data-n="'+listed.indexOf(path[at])+'"]')
 if(former!==current){former?.classList.remove('active');current?.classList.add('active')}
 if(!at)box.scrollTop=0
 if(current&&(rebuilt||former!==current))followMove(box,current)
 $('count').textContent=at+' / '+(path.length-1)
 $('count').title='Lances na linha atual'
 $('prev').disabled=$('first').disabled=at===(trial?.ply??0)||!!puzzle||held()
 $('next').disabled=$('last').disabled=at===path.length-1||!!puzzle||held()
 $('auto').disabled=liveOn()||!!puzzle||held()||path.length===1
 $('review').disabled=locked||!!drill||!!quiz||!!ending||!!duel||!!trial||!puzzle&&(computer()||path.length===1)
 if(!reviewing)$('review').innerHTML=icon(puzzle?'Target':'Activity')+(puzzle?'Outros exercícios':keptReview()?'Avaliar de novo':'Analisar partida')
 $('review').title=!reviewing&&keptReview()?'Análise guardada em '+dayOf(path[0].judged.replace(/-/g,'.')):''
 graph();reportUI()
}
// A lista encolhe quando a janela muda, o gráfico aparece ou o resultado da partida entra. O lance atual continua à vista.
if(globalThis.ResizeObserver)new ResizeObserver(()=>{const box=$('moves'),current=box.querySelector('.active');if(current)followMove(box,current)}).observe($('moves'))
let stopReview,afterReview=null
// --- A análise de cada partida fica guardada e volta quando ela é aberta de novo ---
const keptReview=()=>!puzzle&&!!path[0]?.judged&&path.every(n=>n.ev!=null&&!n.by)
function keepReview(){
 if(!dados||path.length<9||path.some((n,i)=>!Number.isFinite(n.ev)||i<path.length-1&&!n.best?.length))return
 const root=path[0]
 ask('analise-guardar',{inicial:base,lances:path.slice(1).map(n=>n.m),valores:path.map(n=>Math.round(n.ev)),melhores:path.map(n=>(n.best||[]).slice(0,8)),funda:!!root.deep}).then(d=>{root.judged=d.quando;if(path[0]===root){remember();historyUI()}}).catch(()=>say('A análise não pôde ser guardada.'))
}
async function recallReview(){
 if(!dados||path.length<9)return
 const line=path.slice(),d=await ask('analise',{inicial:base,lances:line.slice(1).map(n=>n.m)}).catch(()=>null)
 // Enquanto a resposta vinha, a pessoa pode ter aberto outra partida ou mudado os lances.
 if(!d?.valores||reviewing||line.length!==path.length||line.some((n,i)=>n!==path[i]))return
 line.forEach((n,i)=>{n.ev=d.valores[i];n.best=d.melhores[i].length?d.melhores[i]:undefined;n.by=undefined;evDepth.set(n,18);if(d.tres?.[i]?.length)keptLines.set(n,d.tres[i])})
 line[0].deep=d.funda;line[0].judged=d.quando
 if(!puzzle&&!drill){findBrilliant();remember();render()}
}
function cancelReview(){if(afterReview&&reviewing)power=true;afterReview=null;reviewToken++;reviewing=false;stopReview?.();stopReview=null}
$('review').onclick=()=>{
 if(puzzle)return train()
 if(locked)return say(lockText)
 if(casaMissing())return needCasa()
 if(reviewing){cancelReview();render();think();return}
 startReview(null,keptReview()&&!!path[0].deep)
}
// Com `after`, a análise serve à revisão guiada: nada aparece na tela antes das perguntas.
// A passada comum leva cerca de um quinto de segundo por lance. A funda, meio segundo, e acha erros de final que a outra não vê.
function startReview(after=null,deep=false){
 endDrill(false);cancelReview();threat=null
 if(matchClock){clearClocks();pausedDuel=false}
 if(mode==='play'){mode='analysis';remember()}
 stopAuto();running?.();running=null;reviewing=true;power=!after;afterReview=after;const token=++reviewToken
 let b=new Chess(base),i=0
 render();think()
 // A partida que já veio avaliada do Lichess só precisa conferir os momentos duvidosos.
 if(after&&path.length>8&&path.slice(1).every(n=>n.ev!=null)){path[0].ev??=15;return confirmFaults(token,600)}
 // Mate e empate no tabuleiro não precisam de motor.
 const list=[]
 path.forEach((n,k)=>{
  if(k)b.move(obj(n.m))
  if(!b.moves().length||k===path.length-1&&b.game_over()){n.best=n.by=undefined;n.ev=b.in_checkmate()?(b.turn()==='w'?-30000:30000):0}
  else list.push(k)
 })
 const label=k=>$('review').innerHTML=icon('X')+'Parar · '+k+'/'+list.length
 label(0)
 stopReview=measureMany(list,native?deep?1200:500:255,(k,v,pv)=>{path[k].ev=v;path[k].best=pv;path[k].by=undefined;label(++i);reviewPaint()},ok=>{
  if(token!==reviewToken)return
  if(!ok){cancelReview();render();think();return say('O motor não respondeu.')}
  confirmFaults(token,deep?2500:1000)
 })
}
// As respostas chegam às dezenas por segundo. A tela acompanha no próximo quadro.
let painting=0
function reviewPaint(){if(!painting)painting=requestAnimationFrame(()=>{painting=0;if(reviewing)historyUI()})}
// Mede várias posições da partida. O programa divide o trabalho entre vários motores; sem ele, vai uma de cada vez.
// `each` recebe o índice, a avaliação para as brancas e a melhor linha. Devolve como cancelar.
function measureMany(list,ms,each,done){
 const moves=path.slice(1).map(n=>n.m),first=base.split(' ')[1]==='w',left=new Set(list),ctrl=new AbortController()
 let off=false,stop=null
 const take=(i,lines)=>{
  if(off||!left.delete(i)||!lines?.length)return
  each(i,lines[0].score==null?null:lines[0].score*((i%2===0)===first?1:-1),lines[0].pv.slice(0,8))
 }
 const oneByOne=()=>{
  if(off)return
  const i=left.values().next().value
  if(i==null)return done(true)
  stop=request(new Chess(trail()[i].fen).fen(),ms,1,d=>{if(d.done&&!off){take(i,d.lines);left.delete(i);setTimeout(oneByOne,0)}},-1,i)
 }
 async function together(){
  const motor=isCasa(base)?casaMotor()?.id||'':cfg.engine||''
  const r=await fetch('/analyse',{method:'POST',signal:ctrl.signal,headers:{'Content-Type':'application/json','X-Gambito':bridge},body:JSON.stringify({revisar:list,ms,initial:base,moves,motor,stream:true})})
  const reader=r.body.getReader(),decoder=new TextDecoder()
  let text='',end=null
  while(!off&&!end){
   const part=await reader.read();if(part.done)break
   const rows=(text+decoder.decode(part.value,{stream:true})).split('\n');text=rows.pop()
   for(const row of rows){const d=JSON.parse(row);if(d.done)end=d;else take(d.i,d.lines)}
  }
  if(off)return
  if(end?.travado){off=true;locked=true;cancelReview();return render()}
  if(end?.guardada!==undefined){off=true;cancelReview();render();return say(guardText(end.guardada))}
  if(!end||end.falhou)throw Error()
  done(true)
 }
 if(!list.length)setTimeout(()=>off||done(true),0)
 else if(native)together().catch(()=>{if(!off)oneByOne()})
 else oneByOne()
 return ()=>{off=true;ctrl.abort();stop?.()}
}
function render(){
 railUI()
 // Jogando, o painel da máquina não ajuda: a notação, os comandos e a conversa ficam com o espaço.
 $('desk').classList.toggle('playing',mode==='play'&&!ended&&!trial)
 $('save').disabled=$('lesson').disabled=!!puzzle||!!ending||!!quiz
 draw();strips();meter();historyUI();lines();if(pane==='sketch')sketchDraw()
}
