// Revisão guiada: nos momentos decisivos da partida, primeiro a pergunta, depois a resposta.
// Usa o mesmo mecanismo do treino de erros (`drill`), com `guided` ligado.
function mySide(){
 const tags=path[0].headers||{},names=[account?.nome,...baseList.map(b=>b.jogador)].filter(Boolean).map(s=>s.toLowerCase())
 return names.includes((tags.Black||'').toLowerCase())?'b':names.includes((tags.White||'').toLowerCase())?'w':flip?'b':'w'
}
// Até seis erros da pessoa e dois momentos em que ela puniu bem o erro do outro.
function decisive(side){
 const cost=i=>loss(path[i-1],path[i],whiteMoved(i)),own=i=>whiteMoved(i)===(side==='w')
 const bad=faults(side,1).sort((a,b)=>cost(b)-cost(a)).slice(0,6),good=[]
 for(let i=2;i<path.length;i++)if(own(i)&&path[i-1].best?.length&&verdict(path[i-2],path[i-1],!whiteMoved(i))>=2&&cost(i)<2&&boardAt(i-1).moves().length>2)good.push(i)
 good.sort((a,b)=>cost(b-1)-cost(a-1))
 return [...new Set([...bad,...good.slice(0,2)])].sort((a,b)=>a-b)
}
function guide(side=mySide()){
 if(locked)return say(lockText)
 if(report()&&path.some(n=>n.best))return startGuide(side)
 startReview(()=>startGuide(side))
}
async function guideGame(p){
 try{await openGame(p)}catch(e){return say(e.message)}
 go(0);guide()
}
function startGuide(side){
 const list=decisive(side)
 if(!list.length){power=true;render();think();say('Nenhum momento decisivo das '+cn(side).toLowerCase()+' nesta partida.');return showReport()}
 haltDuel();stopAuto();cancelReview()
 drill={side,list,k:0,right:0,power:true,flip,back:at,from:null,guided:true,answers:[]}
 power=false;flip=side==='b';drillGo()
}
const hiding=()=>!!drill?.guided&&drill.state!=='done'
function guideMove(made){
 const d=drill,i=d.list[d.k],here=path[at],white=g.turn()==='w',u=coord(made),b=new Chess(g.fen());b.move(obj(u))
 const settle=ev=>{
  if(drill!==d||path[at]!==here)return
  const cost=u===here.best[0]||b.in_checkmate()?0:Math.max(0,loss(here,{ev},white))
  const a={i,now:local(made.san),ev,cost,u}
  if(cost<5)return guideDone(a)
  // Vale a primeira resposta, mas a pessoa pode procurar o lance certo.
  d.first??=a;rejectTry();d.state='find'
  d.text=a.now+(u===path[i].m?' foi o lance da partida, e custou caro':' ('+scoreText(ev)+') não resolve')+'. Tente outro ou veja a resposta.';drillUI()
 }
 if(b.in_checkmate())return settle(white?30000:-30000)
 if(u===here.best[0])return settle(here.ev)
 if(u===path[i].m)return settle(path[i].ev)
 if(b.game_over())return settle(0)
 d.state='check';d.text='Conferindo '+local(made.san)+'…';drillUI()
 running?.();running=request(b.fen(),700,1,data=>{
  if(!data.done||drill!==d)return
  if(data.lines?.length)settle(data.lines[0].score*(b.turn()==='w'?1:-1))
  else{dropTry();d.state='find';d.text='Não foi possível conferir. Tente de novo.';drillUI()}
 },-1,-1)
}
// Conta a primeira resposta do momento, mesmo de quem errou e pulou.
function keepFirst(d){
 const a=d.first;if(!a)return
 d.first=null;d.answers.push({...a,old:local(path[a.i].san),fault:verdict(path[a.i-1],path[a.i],whiteMoved(a.i)),best:bestSan(a.i)})
 if(a.now&&a.cost<5)d.right++
}
function guideDone(a){
 const d=drill,here=path[at],played=path[a.i],same=a.u===played.m,best=a.u===here.best[0],fault=verdict(here,played,whiteMoved(a.i))
 const old=local(played.san),value=v=>' ('+scoreText(v)+')'
 d.first??=a;d.state='done';keepFirst(d)
 const tail=best?'':' O melhor era '+bestSan(a.i,4)+value(here.ev)+'.'
 d.text=!a.now?'O melhor era '+bestSan(a.i,4)+value(here.ev)+'. Na partida veio '+old+value(played.ev)+'.':
  same&&best?a.now+', como na partida. Era o melhor lance.':
  same?a.now+' foi o lance da partida'+value(played.ev)+(fault?', e custou caro.':'.')+tail:
  a.now+value(a.ev)+(best?' é o melhor lance.':a.cost<5?' também serve.':' não resolve.')+tail+' Na partida veio '+old+value(played.ev)+'.'
 d.good=!!a.now&&a.cost<5
 historyUI();lines()
 const u=here.best[0],m=played.m
 $('arrows').innerHTML=(m!==u?arrow(m.slice(0,2),m.slice(2,4),paint.R,1):'')+arrow(u.slice(0,2),u.slice(2,4),colors[0],0)
}
function guideEnd(){
 keepFirst(drill)
 const d=drill,side=d.side,ok=d.answers.filter(a=>a.now&&a.cost<5).length,then=d.answers.filter(a=>!a.fault).length
 drill=null;running?.();running=null;power=true;flip=d.flip
 go(Math.min(d.back,path.length-1))
 if(!d.answers.length)return
 modal('Como foi a revisão','<p>Agora você encontrou um bom lance em <b>'+ok+' de '+d.answers.length+'</b> momentos. Na partida foram '+then+'.</p><div class="turning">'+d.answers.map(a=>'<button data-turn="'+a.i+'"><b>'+plyLabel(a.i)+'</b><span>'+(a.now?'Agora '+esc(a.now):'Resposta vista')+' · na partida '+esc(a.old)+' · melhor '+esc(a.best)+'</span><small class="'+(a.now&&a.cost<5?'good':'warn')+'">'+(a.now&&a.cost<5?'Bom':'Rever')+'</small></button>').join('')+'</div><div class="pairButtons"><button class="secondary" id="guideAgain">Repetir a revisão</button><button class="primary" id="guideReport">Ver relatório</button></div>')
 for(const b of $('dialogBody').querySelectorAll('[data-turn]'))b.onclick=()=>{closeModal();nav(+b.dataset.turn)}
 $('guideAgain').onclick=()=>{closeModal();startGuide(side)};$('guideReport').onclick=showReport
}
$('overGuide').onclick=()=>{const side=mode==='play'?human:mySide();openPlayed();guide(side)}
