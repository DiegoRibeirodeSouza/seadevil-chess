// Gráfico da partida. A altura é a chance de vitória: perto do zero cada peão pesa; com dez de vantagem, quase nada muda.
// A divisão em fases é a do Lichess (scalachess, Divider.scala, licença MIT), reescrita aqui.
const placeInfo=new WeakMap()
// Mistura das peças em cada quadrado de 2 por 2, com `w` e `b` peças de cada lado na linha `y`.
function blend(y,w,b){
 if(!w)return b===1?1+y:b===2?y<6?8-y:0:b>2&&y<7?10-y:0
 if(w===1)return !b?9-y:b===1?5+Math.abs(4-y):b===2?11-y:b===3?12-y:0
 if(w===2)return !b?y>2?y:0:b===1?3+y:b===2?7:0
 if(w===3)return !b?y>1?2+y:0:b===1?4+y:0
 return !b&&y>1?2+y:0
}
function survey(b){
 const rows=b.board().slice().reverse(),count=(y,c)=>rows[y].filter(p=>p?.color===c).length
 const men=rows.flat().filter(p=>p&&p.type!=='k'&&p.type!=='p').length
 let mixed=0
 for(let y=0;y<7;y++)for(let x=0;x<7;x++){
  let w=0,k=0
  for(const p of [rows[y][x],rows[y][x+1],rows[y+1][x],rows[y+1][x+1]])if(p)p.color==='w'?w++:k++
  mixed+=blend(y+1,w,k)
 }
 return {men,open:men<=10||count(0,'w')<4||count(7,'b')<4||mixed>150}
}
// Posição depois de cada lance. Só o que é novo na linha precisa ser calculado.
function trail(){
 let b=null
 return path.map((n,i)=>{
  let info=placeInfo.get(n)
  if(info?.base!==base){
   if(!b){b=new Chess(i?placeInfo.get(path[i-1]).fen:base)}
   if(i)b.move(obj(n.m))
   placeInfo.set(n,info={base,fen:b.fen(),...survey(b)})
  }else b=null
  return info
 })
}
// Trechos da partida: nome, primeiro e último meio-lance.
function phases(){
 const last=path.length-1,cut=[]
 if(isCasa(base)){
  // No crazyhouse as peças voltam ao tabuleiro, e a contagem não serve. Valem os mesmos trechos do Início.
  for(const [k,from] of [[0,0],[1,21],[2,51]])if(from<last||!from)cut.push([phaseNames[1][k],from])
 }else{
  const t=trail(),mid=t.findIndex(p=>p.open),end=mid<0?-1:t.findIndex(p=>p.men<=6),names=phaseNames[0]
  if(mid!==0&&end!==0)cut.push([mid>0&&(end<0||mid<end)||end<0?names[0]:names[1],0])
  if(mid>=0&&(end<0||mid<end))cut.push([names[1],mid])
  if(end>=0)cut.push([names[2],end])
 }
 return cut.map(([name,from],i)=>({name,from,to:cut[i+1]?.[1]??last,till:cut[i+1]?cut[i+1][1]-1:last}))
}
const phaseOf=(list,i)=>list.findLast(p=>i>=p.from)||list[0]
// Mostrar o gráfico de uma linha com muitos buracos enganaria. Na revisão e no duelo ele cresce lance a lance.
function chartReady(){
 if(!power||liveOn()||cfg.graph===false||path.length<6)return false
 const known=path.filter(n=>n.ev!=null).length
 return known>1&&(reviewing||!!duel||path.length-known<3)
}
const chartHold=()=>reviewing||!!duel||held()||!!matchClock&&!ended
function markOf(i){return i?verdict(path[i-1],path[i],whiteMoved(i)):0}
// O desenho usa a medida real da caixa, para linhas e letras saírem nítidas.
function drawChart(box,big=false){
 // Ler a medida no meio do passo obriga o navegador a refazer a tela. O observador já a entrega pronta.
 const [w,h]=box.size||[box.clientWidth,box.clientHeight],W=Math.max(220,Math.round(w||400)),H=Math.max(96,Math.round(h||160)),old=box.chart
 const sig=[W,H,base,...path.flatMap(n=>[n,n.ev,n.best?.[0]])]
 if(old&&old.sig.length===sig.length&&sig.every((v,i)=>v===old.sig[i]))return
 const L=big?38:32,R=W-9,T=19,B=H-16,last=path.length-1,mid=(T+B)/2
 const x=i=>+(L+i*(R-L)/last).toFixed(1),y=v=>+(B-winChance(v)*(B-T)/100).toFixed(1),parts=phases()
 const known=path.flatMap((n,i)=>n.ev==null?[]:[i]),line=known.map(i=>x(i)+' '+y(path[i].ev)).join('L'),id=big?'big':'low'
 const area='M'+x(known[0])+' '+mid+'L'+line+'L'+x(known.at(-1))+' '+mid+'z'
 const first=+base.split(' ')[5]||1,shift=base.split(' ')[1]==='w'?0:1,total=(last+shift)/2,step=[2,5,10,20,50].find(n=>total/n<=(big?16:8))||100
 let ticks='',marks=''
 for(let n=Math.ceil(first/step)*step;;n+=step){
  const i=(n-first)*2+1-shift
  if(i>last)break
  if(i>0&&x(i)<R-8)ticks+='<path class="tick" d="M'+x(i)+' '+B+'v4"/><text x="'+x(i)+'" y="'+(H-2)+'" text-anchor="middle">'+n+'</text>'
 }
 for(const i of known){
  const f=markOf(i)
  if(f>(big?0:1))marks+='<circle class="'+['','mild','warn','bad'][f]+'" data-ply="'+i+'" data-kind="'+(whiteMoved(i)?'w':'b')+f+'" cx="'+x(i)+'" cy="'+y(path[i].ev)+'" r="'+(big?[0,3.5,5,6]:[0,0,3.5,4.5])[f]+'"/>'
 }
 const levels=(big?[500,300,100,0,-100,-300,-500]:[300,100,0,-100,-300]).filter(v=>big||H>150||Math.abs(v)!==100)
 box.innerHTML='<svg viewBox="0 0 '+W+' '+H+'" aria-hidden="true"><defs><linearGradient id="'+id+'W" x2="0" y2="1"><stop stop-color="var(--gain)"/><stop offset="1" stop-color="var(--gain)" stop-opacity=".78"/></linearGradient><linearGradient id="'+id+'B" x2="0" y2="1"><stop stop-color="var(--lack)" stop-opacity=".72"/><stop offset="1" stop-color="var(--lack)"/></linearGradient>'+
  '<clipPath id="'+id+'T"><path d="M0 '+T+'H'+W+'V'+mid+'H0z"/></clipPath><clipPath id="'+id+'D"><path d="M0 '+mid+'H'+W+'V'+B+'H0z"/></clipPath><clipPath id="'+id+'L"><path d="'+area+'"/></clipPath></defs>'+
  '<path class="field" d="M'+L+' '+T+'H'+R+'V'+B+'H'+L+'z"/>'+
  '<g clip-path="url(#'+id+'L)"><path fill="url(#'+id+'W)" d="M'+L+' '+T+'H'+R+'V'+mid+'H'+L+'z"/><path fill="url(#'+id+'B)" d="M'+L+' '+mid+'H'+R+'V'+B+'H'+L+'z"/></g>'+
  levels.map(v=>'<path class="'+(v?'rule':'rule zero')+'" d="M'+L+' '+y(v)+'H'+R+'"/><text x="'+(L-6)+'" y="'+(y(v)+4)+'" text-anchor="end">'+(v>0?'+':v<0?'−':'')+Math.abs(v/100)+'</text>').join('')+ticks+
  parts.map((p,k)=>{
   const from=x(p.from),room=x(p.to)-from
   return '<path class="band'+(k%2?' odd':'')+'" d="M'+from+' 0h'+room+'v'+(T-3)+'h-'+room+'z"/>'+(p.from?'<path class="split" d="M'+from+' 0V'+B+'"/>':'')+(room>p.name.length*6.6+8?'<text class="phase" x="'+(from+6)+'" y="12">'+p.name+'</text>':'')
  }).join('')+
  '<path class="curve" d="M'+line+'"/><g class="marks">'+marks+'</g><path class="aim" hidden d="M0 '+T+'V'+B+'"/><g class="now"><path d="M0 '+(T-3)+'V'+B+'"/><path d="M0 '+(T-3)+'V'+B+'"/><circle r="4.5"/></g></svg>'
 box.chart={sig,x,y,L,R,last,parts}
}
function markChart(box){
 const c=box.chart,now=box.querySelector('.now'),i=Math.min(at,c.last),v=path[i].ev
 if(!now)return
 now.setAttribute('transform','translate('+c.x(i)+' 0)')
 const dot=now.querySelector('circle')
 dot.setAttribute('cy',v==null?0:c.y(v));dot.style.display=v==null?'none':''
 box.setAttribute('aria-valuemax',c.last);box.setAttribute('aria-valuenow',i)
 box.setAttribute('aria-valuetext',(i?plyLabel(i)+' '+local(path[i].san):'Início')+(v==null?'':', '+scoreText(v)))
}
function plyAt(box,e){
 const c=box.chart,r=box.getBoundingClientRect(),px=(e.clientX-r.left)*(+box.firstChild.viewBox.baseVal.width)/r.width
 return Math.max(0,Math.min(c.last,Math.round((px-c.L)/(c.R-c.L)*c.last)))
}
function aimChart(box,i){
 const line=box.querySelector('.aim')
 if(i==null)return line.setAttribute('hidden','')
 line.removeAttribute('hidden');line.setAttribute('transform','translate('+box.chart.x(i)+' 0)')
}
// O que dizer de um lance: nome, falha, como a avaliação mudou e o que era melhor.
function plyText(i){
 if(!i)return '<b>Posição inicial</b>'+(path[0].ev==null?'':'<span>'+scoreText(path[0].ev)+'</span>')
 const f=markOf(i),from=path[i-1].ev,to=path[i].ev,better=f&&path[i-1].best?.length&&path[i-1].best[0]!==path[i].m
 return '<b>'+plyLabel(i)+' '+local(path[i].san)+(f?' <em class="'+['','mild','warn','bad'][f]+'">'+verdictMarks[f]+' '+verdictNames[f]+'</em>':'')+'</b><span>'+
  (from==null||!f?scoreText(to):scoreText(from)+' → '+scoreText(to))+(better?' · Melhor: '+local(new Chess(trail()[i-1].fen).move(obj(path[i-1].best[0]))?.san||''):'')+'</span>'
}
function graph(){
 const box=$('graph')
 if(!chartReady()){if(box.innerHTML){box.innerHTML='';box.chart=null}return}
 let plot=box.firstChild
 if(!plot?.classList?.contains('chart')){
  box.innerHTML='<div class="chart" id="chart" role="slider" tabindex="0" aria-label="Gráfico da avaliação, por lance" aria-valuemin="0"></div><button id="chartBig" title="Ampliar o gráfico" aria-label="Ampliar o gráfico">'+icon('Maximize2')+'</button><output id="chartTip" hidden></output>'
  plot=$('chart');bindChart(plot)
  $('chartBig').onclick=()=>report()?showReport():say('O gráfico grande abre depois de Analisar partida.')
 }
 $('chartBig').hidden=!!duel||reviewing
 plot.classList.toggle('still',chartHold())
 drawChart(plot);markChart(plot)
}
// Clicar vai ao lance. Segurar e arrastar percorre a partida.
function bindChart(plot){
 let holding=false,wanted=null
 const tip=$('chartTip')
 const show=i=>{
  aimChart(plot,i);tip.hidden=false;tip.innerHTML=plyText(i)
  const half=tip.offsetWidth/2,w=plot.clientWidth
  tip.style.left=plot.offsetLeft+Math.max(half,Math.min(w-half,plot.chart.x(i)))+'px'
 }
 const step=()=>{const i=wanted;wanted=null;if(i!=null&&i!==at&&!chartHold())go(i)}
 plot.onpointerdown=e=>{
  if(e.button||chartHold())return
  holding=true;plot.setPointerCapture?.(e.pointerId);const i=plyAt(plot,e);if(i!==at)nav(i)
 }
 plot.onpointermove=e=>{
  if(!plot.chart)return
  const i=plyAt(plot,e);show(i)
  if(holding){if(wanted==null)requestAnimationFrame(step);wanted=i}
 }
 plot.onpointerup=plot.onpointercancel=()=>{holding=false}
 // A caixa pode mudar de medida sem que nada mais mude na tela.
 if(globalThis.ResizeObserver)new ResizeObserver(()=>{plot.size=plot.clientWidth?[plot.clientWidth,plot.clientHeight]:null;if(plot.isConnected&&plot.chart&&plot.size){drawChart(plot);markChart(plot)}}).observe(plot)
 plot.onpointerleave=()=>{if(!holding&&plot.isConnected){aimChart(plot,null);tip.hidden=true}}
}
// Gráfico grande do relatório, com a posição de cada lance ao lado.
function bindBig(){
 const box=$('bigChart'),peek=i=>{
  $('peekBoard').innerHTML=miniBoard(new Chess(trail()[i].fen),path[i].m||'')
  $('peekText').innerHTML=plyText(i)+'<small>'+phaseOf(box.chart.parts,i).name+'</small>'
 }
 let wanted=null
 const redraw=()=>{if($('bigChart')!==box)return globalThis.removeEventListener('resize',redraw);drawChart(box,true);markChart(box)}
 globalThis.addEventListener('resize',redraw)
 redraw();peek(at)
 box.onpointermove=e=>{
  const i=plyAt(box,e);aimChart(box,i)
  if(wanted==null)requestAnimationFrame(()=>{const i=wanted;wanted=null;if($('bigChart')===box)peek(i)})
  wanted=i
 }
 box.onpointerleave=()=>{aimChart(box,null);wanted=wanted==null?null:at;peek(at)}
 box.onclick=e=>{const i=plyAt(box,e);closeModal();if(i!==at)nav(i)}
 box.onkeydown=e=>{
  const i={ArrowLeft:at-1,ArrowRight:at+1,Home:0,End:path.length-1}[e.key]
  if(i==null)return
  e.preventDefault();e.stopPropagation();nav(i);markChart(box);peek(at)
 }
 // Apontar uma contagem do quadro destaca só aqueles lances.
 for(const cell of $('dialogBody').querySelectorAll('[data-count]')){
  const only=on=>{for(const dot of box.querySelectorAll('.marks circle'))dot.classList.toggle('dim',on&&dot.dataset.kind!==cell.dataset.count)}
  cell.onpointerenter=()=>only(true);cell.onpointerleave=()=>only(false)
 }
}
