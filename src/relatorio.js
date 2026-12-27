// Relatório da partida e treino dos próprios erros.
// Chance de vitória e precisão seguem as fórmulas publicadas pelo Lichess
// (AccuracyPercent.scala e winningChances.ts), escritas de novo aqui.
function winChance(v){
 v=Math.max(-1000,Math.min(1000,v))
 return 100/(1+Math.exp(-.00368208*v))
}
// Num duelo, cada posição foi avaliada pelo motor da vez. A nota de um não se compara com a do outro.
const mixed=(a,b)=>(a.by||'')!==(b.by||'')
function swing(before,after,white){
 return before.ev==null||after.ev==null||mixed(before,after)?0:(winChance(before.ev)-winChance(after.ev))*(white?1:-1)
}
// O lance escolhido pelo próprio motor não é erro, mesmo que a avaliação oscile de uma posição para outra.
function loss(before,after,white){
 return after.m&&before.best?.[0]===after.m?0:swing(before,after,white)
}
// 1 imprecisão, 2 erro, 3 erro grave. Perder um peão numa posição ganha não é erro grave.
function verdict(before,after,white){
 const d=loss(before,after,white)
 return d>=15?3:d>=10?2:d>=5?1:0
}
function whiteMoved(i){return (base.split(' ')[1]==='w')===(i%2===1)}
function moveAccuracy(d){return d<=0?100:Math.max(0,Math.min(100,103.1668*Math.exp(-.04354415*d)-3.1669+1))}
function deviation(list){const m=list.reduce((a,b)=>a+b,0)/list.length;return Math.sqrt(list.reduce((a,b)=>a+(b-m)**2,0)/list.length)}
// Sem limites, vale a partida inteira. As fases usam o mesmo cálculo, só com os lances delas.
function report(from=1,to=path.length-1){
 if(path.length<3||path.some(n=>n.ev==null||n.by))return null
 const win=path.map(n=>winChance(n.ev)),size=Math.max(2,Math.min(8,Math.floor((path.length-1)/10)))
 const sides={w:null,b:null}
 for(const c of 'wb'){
  const count=[0,0,0,0],list=[]
  let cp=0
  for(let i=Math.max(1,from);i<=to;i++){
   if(whiteMoved(i)!==(c==='w'))continue
   const start=Math.min(Math.max(0,i-size+1),Math.max(0,win.length-size))
   const weight=Math.max(.5,Math.min(12,deviation(win.slice(start,start+size))))
   list.push([moveAccuracy(loss(path[i-1],path[i],c==='w')),weight])
   count[verdict(path[i-1],path[i],c==='w')]++
   const clip=v=>Math.max(-1000,Math.min(1000,v))
   if(path[i-1].best?.[0]!==path[i].m)cp+=Math.max(0,(clip(path[i-1].ev)-clip(path[i].ev))*(c==='w'?1:-1))
  }
  if(!list.length)continue
  const mean=list.reduce((a,[x,w])=>a+x*w,0)/list.reduce((a,[,w])=>a+w,0)
  const harmonic=list.length/list.reduce((a,[x])=>a+1/Math.max(x,1),0)
  sides[c]={accuracy:Math.round((mean+harmonic)/2),count,cp:Math.round(cp/list.length),moves:list.length}
 }
 return sides
}
function faults(side,least=2){
 const out=[]
 for(let i=1;i<path.length;i++)if((!side||whiteMoved(i)===(side==='w'))&&verdict(path[i-1],path[i],whiteMoved(i))>=least&&path[i-1].best?.length&&path[i-1].best[0]!==path[i].m)out.push(i)
 return out
}
// Lances a treinar. Com poucos erros, entram também as imprecisões.
function practice(side){const list=faults(side);return list.length>2?list:faults(side,1)}
function bestSan(i,count=1){
 const b=boardAt(i-1),out=[]
 for(const u of path[i-1].best.slice(0,count)){const m=b.move(obj(u));if(!m)break;out.push(local(m.san))}
 return out.join(' ')
}
const verdictNames=['','Imprecisão','Erro','Erro grave'],verdictMarks=['','?!','?','??']
// A primeira passada é rápida e pode achar pequeno um erro grande. Todo lance que parece ter custado algo é conferido com mais tempo.
function confirmFaults(token,ms=1000){
 // Nenhum lance melhora a própria posição: quando a avaliação sobe para quem jogou, a conta de antes ou a de depois está errada.
 const doubts=path.flatMap((n,i)=>{const d=i?Math.abs(swing(path[i-1],n,whiteMoved(i))):0;return d>=2.5?[[i,d]]:[]}).sort((a,b)=>b[1]-a[1]).slice(0,12)
 const list=native?[...new Set(doubts.flatMap(([i])=>[i-1,i]))].filter(i=>i<path.length-1||!boardAt(i).game_over()):[]
 let k=0
 const label=()=>$('review').innerHTML=icon('X')+'Conferindo · '+k+'/'+list.length
 if(list.length)label()
 stopReview=measureMany(list,ms,(i,v,pv)=>{path[i].ev=v;path[i].best=pv;path[i].by=undefined;k++;label();reviewPaint()},()=>{
  if(token!==reviewToken)return
  const then=afterReview
  reviewing=false;afterReview=null;findBrilliant()
  if(then){power=true;remember();return then()}
  path[0].deep=ms>1000;if(path.length>10)did('analise')
  remember();render();think();say('Partida analisada. Clique no gráfico para ir a um lance.')
 })
}
function reportUI(){
 drillUI()
 const box=$('report'),r=!puzzle&&!drill&&!reviewing&&power&&mode==='analysis'&&!trial&&!duel?report():null
 box.hidden=!r
 sealed=r&&at?grade(at):'';sealUI()
 if(!r)return
 const k=sealed,better=['mild','warn','bad'].includes(k)&&path[at-1].best?.length&&path[at-1].best[0]!==path[at].m
 box.innerHTML='<p>'+(k?gradeIcon(k)+'<b class="'+k+'">'+grades[k]+'</b>'+(better?' Melhor era <button id="seeBest" title="Explorar esta linha">'+bestSan(at,4)+'</button>':''):'Partida analisada')+'</p>'+
  '<button id="openReport" title="Precisão dos dois lados e os momentos decisivos">'+['w','b'].filter(c=>r[c]).map(c=>'<i class="pawnDot '+c+'"></i>'+r[c].accuracy+'%').join(' ')+'<span>Relatório</span></button>'
 if(better)$('seeBest').onclick=()=>{const pv=path[at-1].best.slice();nav(at-1);showPV(pv)}
 $('openReport').onclick=showReport
}
// Quanto deve levar a análise funda, em dezenas de segundos: um motor por núcleo.
const deepTime=()=>Math.ceil((path.length*1.2+60)/Math.min(6,navigator.hardwareConcurrency||2)/10)*10
const canDeepen=()=>native&&!path[0].deep&&!live&&!locked
function showReport(){
 const r=report();if(!r)return
 const tags=path[0].headers||{},who=c=>{const s=tags[c==='w'?'White':'Black'];return s&&s!=='?'?s:cn(c)}
 const row=(name,f,tip='')=>'<tr'+(tip?' title="'+tip+'"':'')+'><th>'+name+'</th>'+['w','b'].map(c=>'<td>'+(r[c]?f(r[c]):'—')+'</td>').join('')+'</tr>',counts=tallies(),some=k=>counts.w[k]||counts.b[k]
 const tally=(name,k,f=0)=>f||some(k)?'<tr><th>'+gradeIcon(k)+name+'</th>'+['w','b'].map(c=>'<td'+(f?' data-count="'+c+f+'"':'')+'>'+(r[c]?counts[c][k]||0:'—')+'</td>').join('')+'</tr>':''
 const parts=phases().map(p=>[p,report(p.from,p.till)])
 const turning=faults(null,1).map(i=>[i,loss(path[i-1],path[i],whiteMoved(i))]).sort((a,b)=>b[1]-a[1]).slice(0,6).sort((a,b)=>a[0]-b[0])
 modal('Relatório da partida','<div class="bigChart"><div class="chart" id="bigChart" role="slider" tabindex="0" aria-label="Gráfico da avaliação, por lance" aria-valuemin="0"></div><div class="peekGame"><div class="mini" id="peekBoard"></div><p id="peekText" role="status"></p></div></div><div class="reportCols"><div><table class="score"><tr><td></td>'+['w','b'].map(c=>'<th scope="col"><i class="pawnDot '+c+'"></i>'+esc(who(c))+'</th>').join('')+'</tr>'+
  row('Precisão',x=>'<b class="big">'+x.accuracy+'%</b>')+tally('Brilhantes','bril')+tally('Melhores lances','best')+tally('Excelentes','fine')+tally('Bons','good')+tally('De livro','book')+tally('Imprecisões','mild',1)+tally('Erros','warn',2)+tally('Erros graves','bad',3)+
  row('Perda média por lance',x=>(x.cp/100).toFixed(2).replace('.',',')+' peão','Quanto cada lance piorou a posição, em média')+
  (parts.length>1?'<tr class="cap"><th colspan="3">Precisão por fase</th></tr>'+parts.map(([p,q])=>'<tr><th>'+p.name+'</th>'+['w','b'].map(c=>'<td>'+(q?.[c]?q[c].accuracy+'%':'—')+'</td>').join('')+'</tr>').join(''):'')+'</table></div><div>'+
  (turning.length?'<h3>Onde a partida mudou</h3><div class="turning">'+turning.map(([i])=>{
   const f=verdict(path[i-1],path[i],whiteMoved(i))
   return '<button data-turn="'+i+'"><b>'+plyLabel(i)+' '+local(path[i].san)+'<em class="'+['','mild','warn','bad'][f]+'">'+verdictMarks[f]+'</em></b><span>Melhor: '+bestSan(i,3)+'</span><small>'+scoreText(path[i-1].ev)+' → '+scoreText(path[i].ev)+'</small></button>'
  }).join('')+'</div>':'<p>'+(['w','b'].some(c=>r[c]?.count.slice(1).some(Boolean))?'Clique em Analisar partida para ver os lances melhores.':'Nenhum erro importante dos dois lados.')+'</p>')+'</div></div>'+
  '<button class="secondary" id="reportGuide" data-i="CircleHelp">Rever com perguntas, de '+cn(mySide()).toLowerCase()+'</button><div class="drills">'+['w','b'].map(c=>{const n=practice(c).length;return '<button class="primary" data-drill="'+c+'"'+(n?'':' disabled')+'>'+(n?'Treinar '+n+(n>1?' lances':' lance')+' das '+cn(c).toLowerCase():'Nada a treinar das '+cn(c).toLowerCase())+'</button>'}).join('')+'</div>'+
  (canDeepen()?'<div class="deepen"><button class="secondary" id="deepen" data-i="ScanSearch">Aprofundar análise</button><small>Leva cerca de '+deepTime()+' segundos e acha erros mais difíceis de ver, comuns nos finais.</small></div>':'')+
  '<small>A precisão compara cada lance com o melhor do motor, pela chance de vitória. '+(path[0].deep?'Esta é a análise aprofundada. Mesmo ela pode diferir de outros sites.':'É uma estimativa rápida e pode diferir de outros sites.')+'</small>')
 bindBig()
 if($('deepen'))$('deepen').onclick=()=>{closeModal();startReview(null,true)}
 $('reportGuide').onclick=()=>{closeModal();guide()}
 for(const b of $('dialogBody').querySelectorAll('[data-turn]'))b.onclick=()=>{closeModal();nav(+b.dataset.turn)}
 for(const b of $('dialogBody').querySelectorAll('[data-drill]'))b.onclick=()=>{closeModal();startDrill(b.dataset.drill)}
}
// Treino dos erros: volta à posição anterior ao erro e pede um lance melhor.
let drill=null
function startDrill(side){
 const list=practice(side)
 if(!list.length)return
 haltDuel();stopAuto();cancelReview()
 drill={side,list,k:0,right:0,power,flip,back:at,from:null}
 power=false;flip=side==='b';drillGo()
}
function drillGo(){
 const i=drill.list[drill.k]
 Object.assign(drill,{from:path[i-1],state:'find',text:'',first:null})
 go(i-1)
}
function endDrill(back=true){
 if(!drill)return
 if(deck&&back)return endDeck()
 if(drill.guided&&back)return guideEnd()
 const d=drill
 drill=null;running?.();running=null;power=d.power
 if(back){flip=d.flip;go(Math.min(d.back,path.length-1));say(d.right+' de '+d.list.length+' resolvidos.')}
}
function drillMove(m){
 if(drill.state!=='find')return
 const b=boardAt(at),made=b.move(m),mine=drill,here=path[at],i=drill.list[drill.k],white=g.turn()==='w'
 if(!made){selected='';legal=[];draw();return}
 showTry(made)
 if(mine.guided)return guideMove(made)
 const san=local(made.san)
 const finish=(ok,text)=>{
  if(drill!==mine||path[at]!==here)return
  mine.state=ok?'done':'find';mine.text=text
  if(ok)mine.right++;else mine.missed=true
  if(ok)gradeCard();else rejectTry()
  drillUI();if(ok)drillAnswer()
 }
 if(coord(made)===here.best[0]||b.in_checkmate())return finish(true,san+' é o melhor lance.')
 if(coord(made)===path[i].m)return finish(false,san+' foi o lance da partida. Procure outro.')
 mine.state='check';mine.text='Conferindo '+san+'…';drillUI()
 if(b.game_over())return judge(0)
 function judge(ev){
  const d=loss(here,{ev},white)
  finish(d<5,d<5?san+' também serve. O motor preferia '+bestSan(i)+'.':san+' ainda não resolve. Tente outro.')
 }
 running?.();running=request(b.fen(),700,1,data=>{
  if(!data.done||drill!==mine)return
  if(data.lines?.length)judge(data.lines[0].score*(b.turn()==='w'?1:-1))
  else{dropTry();mine.state='find';mine.text='Não foi possível conferir. Tente de novo.';drillUI()}
 },-1,-1)
}
function drillUI(){
 $('drillBar').hidden=!drill
 if(!drill)return
 const i=drill.list[drill.k],last=deck?deck.k===deck.list.length-1:drill.k===drill.list.length-1,done=drill.state==='done'
 $('drillOpen').hidden=!deck||!done;$('drillDrop').hidden=!deck
 const card=deck?.list[deck.k]
 $('drillTitle').textContent=deck?'Erro '+(deck.k+1)+' de '+deck.list.length+' · contra '+card.rival+(card.data?', '+card.data.split('.').reverse().join('/'):''):(drill.guided?'Momento ':'Lance ')+(drill.k+1)+' de '+drill.list.length+' · '+cn(drill.side)+' jogam'
 $('drillText').textContent=drill.text||(drill.guided?(at?'Depois de '+plyLabel(at)+' '+local(path[at].san)+', o que':'O que')+' você jogaria aqui?':(deck?cn(drill.side)+' jogam. Você jogou ':'Na partida veio ')+plyLabel(i)+' '+local(path[i].san)+'. Encontre um lance melhor.')
 $('drillText').className=done&&(!drill.guided||drill.good)?'good':''
 $('drillShow').hidden=done;$('drillShow').disabled=drill.state==='check'
 $('drillNext').textContent=last?'Concluir':done?'Próximo':'Pular'
 $('drillNext').className=done?'primary':''
}
$('drillShow').onclick=()=>{dropTry();const i=drill.list[drill.k];running?.();if(drill.guided)return guideDone({i,now:'',u:'',cost:99});drill.state='done';drill.text='A resposta era '+bestSan(i,4)+'.';drill.missed=true;gradeCard();drillUI();drillAnswer()}
function drillAnswer(){const u=path[at].best[0];$('arrows').innerHTML=arrow(u.slice(0,2),u.slice(2,4),colors[0],0)}
$('drillNext').onclick=()=>{if(deck)return nextCard();if(drill.guided)keepFirst(drill);if(drill.k===drill.list.length-1)return endDrill();drill.k++;running?.();drillGo()}
$('drillEnd').onclick=()=>endDrill()
