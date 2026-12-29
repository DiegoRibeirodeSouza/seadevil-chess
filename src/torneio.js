// Torneio entre motores. As partidas correm no programa local, em segundo plano; esta tela só mostra.
let cupCrazy=null,cup=null,cupId=null,cupForm=false,cupTimer=null,cupNow={ativo:false,feito:0,total:0},cupAll=false
const cupPaces=[['lance',100,'0,1 s por lance'],['lance',500,'0,5 s por lance'],['lance',2000,'2 s por lance'],['relogio',10000,100,'10 s + 0,1'],['relogio',60000,1000,'1 min + 1 s'],['relogio',180000,2000,'3 min + 2 s'],['relogio',600000,5000,'10 min + 5 s'],['nos',10000,'10 mil posições por lance'],['nos',100000,'100 mil posições por lance'],['nos',1000000,'1 milhão de posições por lance']]
const paceName=r=>cupPaces.find(p=>r.every((v,i)=>p[i]===v))?.at(-1)||(r[0]==='lance'?decimal(r[1]/1000)+' s por lance':r[0]==='nos'?count(r[1])+' posições por lance':decimal(r[1]/60000)+' min + '+r[2]/1000+' s')
// Uma partida entre motores tem uns 100 meios-lances jogados por eles.
const paceCost=r=>r[0]==='lance'?r[1]/10:r[0]==='nos'?r[1]/8000:Math.min(2*(r[1]+50*r[2])/1000*.7,3600)
const longTime=s=>s<90?'menos de 2 minutos':s<5400?'cerca de '+Math.round(s/60)+' minutos':'cerca de '+decimal(s/3600,s<36000?1:0)+' horas'
function cupUI(now){
 const was=cupNow;cupNow=now||{ativo:false,feito:0,total:0}
 const b=$('cupPill');b.hidden=!cupNow.ativo
 if(cupNow.ativo)b.textContent='Torneio · '+cupNow.feito+' de '+cupNow.total
 if(was.ativo&&!cupNow.ativo&&view!=='torneio')say(was.total&&cupNow.feito>=cupNow.total?'O torneio terminou.':'O torneio parou.')
 if(view==='torneio'&&!cupForm&&(was.feito!==cupNow.feito||was.ativo!==cupNow.ativo))openCup(cupId)
}
$('cupPill').onclick=()=>{cupForm=false;openCup(cupNow.id)}
let cupRequest=0
async function openCup(id=null){
 if(busyLive())return
 clearTimeout(cupTimer)
 if(!dados)return page('torneio','Torneio','<div class="panel"><p>O torneio precisa do programa instalado. A página aberta direto no navegador não acessa os motores.</p></div>',()=>openCup())
 const ticket=++cupRequest,from=view,form=cupForm,here=path[at]
 const stale=()=>ticket!==cupRequest||view!==from||form!==cupForm||here!==path[at]||liveOn()||locked
 let d
 try{[d]=await Promise.all([ask('torneio',id?{id}:{}),loadMotors()])}catch(e){if(stale())return;return page('torneio','Torneio','<p class="bad">'+esc(e.message)+'</p>',()=>openCup(id))}
 if(stale())return
 cup=d;cupId=d.torneio?.id||null
 if(!d.torneio||cupForm)return drawCupForm()
 drawCup()
}
function drawCupForm(){
 const last=cfg.cup||{},crazy=cupCrazy??=!!last.variante,same=!!last.variante===crazy
 const real=motorList.filter(m=>!m.grupo&&!!m.variante===crazy),maia=crazy?[]:humans(),pick=new Set((same&&last.motores||[]).filter(i=>motorList.some(m=>m.id===i&&!!m.variante===crazy)))
 // Um motor vê milhões de posições e o outro, milhares: no crazyhouse o ritmo é sempre por tempo.
 const paces=cupPaces.map((p,i)=>[p,i]).filter(([p])=>!crazy||p[0]!=='nos')
 if(pick.size<2){pick.clear();real.slice(0,2).forEach(m=>pick.add(m.id))}
 const rounds=[1,5,10,25,50,100],now=Math.max(0,crazy&&last.ritmo?.[0]==='nos'?0:cupPaces.findIndex(p=>JSON.stringify(p.slice(0,-1))===JSON.stringify(last.ritmo)))
 const chip=m=>'<button type="button" data-pick="'+esc(m.id)+'" aria-pressed="'+pick.has(m.id)+'">'+esc(m.nome)+'</button>'
 page('torneio','Novo torneio','<div class="split"><section class="panel cupForm">'+options('cupKind','Jogo',['Xadrez comum','Crazyhouse'],+crazy)+'<h3>Quem joga</h3><div class="chips" id="cupWho">'+real.map(chip).join('')+maia.map(chip).join('')+'</div>'+
  (real.length+maia.length<2?'<p class="warn">'+(crazy?'O crazyhouse precisa de dois motores próprios, o Fairy-Stockfish e o CrazyAra. Baixe o que falta para montar o torneio.':'Só há um motor neste computador. Baixe outro para montar um torneio.')+'</p>':crazy?'':'<p class="soft">De dois a oito.</p>')+'<div class="row"><button class="secondary" id="cupMotors">Baixar outros motores</button></div>'+
  options('cupMode','Como',['Todos contra todos','O primeiro contra os outros'],last.desafio?1:0)+
  '<label>Ritmo<select id="cupPace">'+[['lance','Tempo por lance'],['relogio','Relógio'],['nos','Posições calculadas']].filter(([k])=>paces.some(([p])=>p[0]===k)).map(([k,t])=>'<optgroup label="'+t+'">'+paces.map(([p,i])=>p[0]===k?'<option value="'+i+'"'+(i===now?' selected':'')+'>'+p.at(-1)+'</option>':'').join('')+'</optgroup>').join('')+'</select><small id="cupPaceNote"></small></label>'+
  options('cupRounds','Partidas por dupla',rounds.map(n=>String(n*2)),Math.max(0,rounds.indexOf(last.voltas||5)))+
  '<label class="keep"><input type="checkbox" id="cupShort"'+(last.encurtar===false?'':' checked')+'>Encerrar a partida quando os dois motores concordam que está decidida</label>'+
  '<label class="keep"><input type="checkbox" id="cupPonder"'+(last.refletir?' checked':'')+'>Cada motor também calcula na vez do outro</label><p class="warn" id="cupPonderWarn" hidden>Isto dobra o trabalho do computador: os dois motores calculam ao mesmo tempo. Desligado, só um calcula por vez.</p>'+
  '<p id="cupPlan" role="status"></p><div class="bad" id="baseErr" role="alert"></div><button class="primary" id="cupGo" data-i="Play">Começar o torneio</button></section>'+
  '<div class="sideCol"><div class="panel"><h3>Como funciona</h3><p>Cada dupla joga cada abertura duas vezes, trocando de cor, para a abertura não favorecer ninguém.</p><p>Todos usam um núcleo e a mesma memória. O torneio corre em segundo plano, com prioridade baixa: você pode analisar enquanto isso.</p><p>Fechar a janela interrompe. Depois é só continuar de onde parou.</p></div></div></div>',()=>openCup(cupId),
  cup.lista.length?'<button class="secondary" id="cupBack">Ver o último torneio</button>':'')
 if($('cupBack'))$('cupBack').onclick=()=>{cupForm=false;openCup()}
 const plan=()=>{
  const n=pick.size,pairs=+$('cupMode').value?n-1:n*(n-1)/2,games=pairs*rounds[+$('cupRounds').value]*2,r=cupPaces[+$('cupPace').value].slice(0,-1)
  $('cupPlan').textContent=n<2?'Escolha pelo menos dois motores.':count(games)+' partidas, '+longTime(games*paceCost(r))+'.'
  $('cupPaceNote').textContent=r[0]==='nos'?'O resultado não depende do que mais o computador estiver fazendo.':r[0]==='relogio'?'Quem estoura o tempo perde.':'Todos pensam o mesmo tempo em cada lance.'
  $('cupGo').disabled=n<2||cupNow.ativo
 }
 for(const b of $('cupWho').children)b.onclick=()=>{
  const id=b.dataset.pick
  if(pick.has(id))pick.delete(id);else if(pick.size<8)pick.add(id);else return say('O torneio aceita até oito motores.')
  b.setAttribute('aria-pressed',pick.has(id));plan()
 }
 $('cupPonder').onchange=()=>{$('cupPonderWarn').hidden=!$('cupPonder').checked};$('cupPonder').onchange()
 $('cupKind').onchange=()=>{cupCrazy=!!+$('cupKind').value;drawCupForm()}
 if(real.length+maia.length<3)$('cupMode').parentElement.hidden=true
 $('cupMode').onchange=$('cupRounds').onchange=$('cupPace').onchange=plan;plan()
 if(cupNow.ativo)$('cupPlan').textContent='Há um torneio em andamento. Interrompa-o antes de começar outro.'
 $('cupMotors').onclick=openMotors
 $('cupGo').onclick=async()=>{
  const config={motores:[...pick],desafio:pick.size>2&&!!+$('cupMode').value,...(crazy?{variante:'crazyhouse'}:{}),ritmo:cupPaces[+$('cupPace').value].slice(0,-1),voltas:rounds[+$('cupRounds').value],encurtar:$('cupShort').checked,refletir:$('cupPonder').checked}
  try{const {id}=await ask('torneio-criar',{config});cfg.cup=config;put('cfg',cfg);cupForm=false;cupNow={ativo:true,id,feito:0,total:0};openCup(id)}catch(e){fail(e,'baseErr')}
 }
}
const cupScore=([v,e,d])=>points(v+e/2)+' / '+(v+e+d)
function cupVerdict(t){
 const [a,b]=t.linhas
 if(!t.feito)return 'As partidas aparecem aqui conforme terminam.'
 if(t.certeza==null)return ''
 const [v,,d]=a.contra[b.motor]
 if(v+d===0)return 'Só empates entre '+a.nome+' e '+b.nome+' até aqui.'
 if(v+d<4)return 'Ainda há poucas partidas para comparar '+a.nome+' e '+b.nome+'.'
 const sure=Math.min(99,Math.max(t.certeza,100-t.certeza)),first=t.certeza>=50?a:b
 return sure>=95?first.nome+' é mesmo mais forte: '+sure+'% de certeza no confronto direto.':sure>=80?first.nome+' provavelmente é mais forte, com '+sure+'% de certeza no confronto direto.':'Entre '+a.nome+' e '+b.nome+' ainda não dá para dizer quem é mais forte. Faltam partidas.'
}
function drawCup(){
 const t=cup.torneio,on=cupNow.ativo&&(!cup.agora.id||cup.agora.id===t.id)||cup.agora.id===t.id,over=t.feito>=t.total,many=t.linhas.length>2
 const word={1:'1 a 0',0:'0 a 1','0.5':'½ a ½'},games=t.jogos.slice().reverse(),shownGames=cupAll?games:games.slice(0,20)
 page('torneio','Torneio','<div class="split"><section id="cupMain"><div class="panel"><p class="cupLine"><b>'+(over?'Encerrado':on?'Em andamento':'Interrompido')+'</b> <span id="cupCount">'+t.feito+' de '+t.total+' partidas</span> · '+(t.variante?'Crazyhouse · ':'')+paceName(t.ritmo)+(t.desafio?' · '+esc(t.nomes[0])+' contra os outros':'')+'</p><progress max="'+t.total+'" value="'+t.feito+'" aria-label="Andamento do torneio"></progress>'+
  (t.aviso?'<p class="bad">'+esc(t.aviso)+'</p>':'')+
  '<table class="cupTable"><thead><tr><th></th><th>Motor</th><th>Pontos</th><th title="Vitórias, empates e derrotas">V · E · D</th><th title="Diferença de força para os adversários deste torneio, com margem de 95%">Força</th></tr></thead><tbody>'+t.linhas.map((l,i)=>'<tr><td>'+(i+1)+'</td><th scope="row">'+esc(l.nome)+(l.falhas?' <small class="bad">'+l.falhas+(l.falhas>1?' falhas':' falha')+'</small>':'')+'</th><td><b>'+points(l.pontos)+'</b> <small>de '+l.jogos+'</small></td><td>'+l.v+' · '+l.e+' · '+l.d+'</td><td>'+(l.elo==null||l.margem>400?'<span title="São precisas mais partidas">—</span>':(l.elo>0?'+':l.elo<0?'−':'')+Math.abs(l.elo)+(l.margem?' <small>± '+l.margem+'</small>':''))+'</td></tr>').join('')+'</tbody></table><p class="cupVerdict">'+esc(cupVerdict(t))+'</p></div>'+
  (many?'<div class="panel"><h3>Confrontos diretos</h3><div class="cross"><table class="cupTable"><thead><tr><th></th>'+t.linhas.map((l,i)=>'<th title="'+esc(l.nome)+'">'+(i+1)+'</th>').join('')+'</tr></thead><tbody>'+t.linhas.map((l,i)=>'<tr><th scope="row">'+(i+1)+' '+esc(l.nome)+'</th>'+t.linhas.map(m=>{const c=l.contra[m.motor],n=c[0]+c[1]+c[2],p=n?(c[0]+c[1]/2)/n:0;return '<td'+(n?' class="'+(p>.5?'up':p<.5?'down':'')+'" title="'+c[0]+' vitórias, '+c[1]+' empates, '+c[2]+' derrotas"':'')+'>'+(l===m?'':n?cupScore(c):'—')+'</td>'}).join('')+'</tr>').join('')+'</tbody></table></div></div>':'')+
  (games.length?'<div class="panel"><h3>Partidas</h3><div class="cupGames">'+shownGames.map(j=>'<button data-n="'+j.n+'" title="Abrir na análise"><small>'+(j.n+1)+'</small><span'+(j.res===1?' class="top"':'')+'>'+esc(t.nomes[j.b])+'</span><em>'+word[j.res]+'</em><span'+(j.res===0?' class="top"':'')+'>'+esc(t.nomes[j.p])+'</span><small'+(j.falhou!=null?' class="bad"':'')+'>'+esc(j.motivo)+' · '+j.lances+' lances</small></button>').join('')+'</div>'+(games.length>shownGames.length?'<button class="secondary" id="cupMore">Mostrar as '+games.length+' partidas</button>':'')+'</div>':'')+'</section>'+
  '<div class="sideCol"><div class="panel" id="cupLive"'+(on?'':' hidden')+'><div class="cupSide" id="cupTop"></div><div class="mini" id="cupBoard"></div><div class="cupSide" id="cupBottom"></div></div><div class="panel"><div class="row">'+
   (on?'<button class="secondary" id="cupStop" data-i="Pause">Interromper</button>':over?'':'<button class="primary" id="cupStart" data-i="Play">Continuar</button>')+'<button class="'+(over?'primary':'secondary')+'" id="cupNew" data-i="Plus">Novo torneio</button>'+(games.length?'<button class="secondary" id="cupSave" data-i="Download">Baixar PGN</button>':'')+'<button class="secondary" id="cupDrop" data-i="Trash2">Excluir</button></div><div class="bad" id="baseErr" role="alert"></div>'+
   (cup.lista.length>1?'<label>Torneios guardados<select id="cupList">'+cup.lista.map(x=>'<option value="'+x.id+'"'+(x.id===t.id?' selected':'')+'>'+x.criado.slice(8,10)+'/'+x.criado.slice(5,7)+' '+x.criado.slice(11)+' · '+esc(x.nomes.join(', ').slice(0,60))+' · '+x.feito+' de '+x.total+'</option>').join('')+'</select></label>':'')+'</div></div></div>',()=>openCup(cupId))
 const go1=async f=>{try{await f()}catch(e){fail(e,'baseErr')}}
 if($('cupStop'))$('cupStop').onclick=()=>go1(async()=>{await ask('torneio-parar',{id:t.id});cupNow={...cupNow,ativo:false};$('cupPill').hidden=true;await openCup(t.id)})
 if($('cupStart'))$('cupStart').onclick=()=>go1(async()=>{await ask('torneio-seguir',{id:t.id});cupNow={ativo:true,id:t.id,feito:t.feito,total:t.total};await openCup(t.id)})
 if($('cupMore'))$('cupMore').onclick=()=>{cupAll=true;drawCup()}
 if($('cupSave'))$('cupSave').onclick=()=>go1(async()=>saveFile('torneio-'+t.id+'.pgn',(await ask('torneio-pgn',{id:t.id})).pgn,'application/x-chess-pgn'))
 if($('cupList'))$('cupList').onchange=()=>{cupAll=false;openCup(+$('cupList').value)}
 $('cupNew').onclick=()=>{cupForm=true;drawCupForm()}
 $('cupDrop').onclick=()=>{if(confirm('Excluir este torneio e as '+t.feito+' partidas dele?'))go1(async()=>{await ask('torneio-excluir',{id:t.id});cupAll=false;await openCup()})}
 for(const b of $('pageBody').querySelectorAll('[data-n]'))b.onclick=()=>go1(async()=>{
  const {pgn}=await ask('torneio-partida',{id:t.id,n:+b.dataset.n})
  if(view!=='torneio'||locked||liveOn()||trial||puzzle)return
  series=null;readGame(pgn);go(0)
 })
 if(on){drawCupBoard(cup.agora);cupTimer=setTimeout(watchCup,500)}
}
function drawCupBoard(a){
 if(!a?.fen||!$('cupBoard')||!cup.torneio)return
 const names=cup.torneio.nomes,side=c=>'<i class="pawnDot '+c+'"></i><b>'+esc(names[c==='w'?a.b:a.p])+'</b><span>'+(a.relogio?timeText(a.relogio[c==='w'?0:1]*1000,a.relogio[c==='w'?0:1]<10):'')+'</span>'+(a.notas?.[+(c==='b')]!=null?'<em title="O que '+esc(names[c==='w'?a.b:a.p])+' acha da posição. Positivo favorece as brancas.">'+scoreText(a.notas[+(c==='b')])+'</em>':'')
 const b=new Chess(a.fen)
 $('cupTop').innerHTML=side('b')+pocketNote(b,'b');$('cupBottom').innerHTML=side('w')+pocketNote(b,'w')
 $('cupBoard').innerHTML=miniBoard(b,a.lance,false)
}
async function watchCup(){
 clearTimeout(cupTimer)
 if(view!=='torneio'||cupForm||document.hidden&&(cupTimer=setTimeout(watchCup,1500)))return
 try{
  const {agora}=await ask('torneio-agora')
  if(view!=='torneio'||cupForm)return
  // Terminou ou parou: a tabela vem pela conexão em espera, mas esta tela não depende dela.
  if(!agora.id){cupNow={...cupNow,ativo:false};$('cupPill').hidden=true;return void openCup(cupId)}
  if(agora.id===cupId){drawCupBoard(agora);if(cup.torneio&&agora.feito!==cup.torneio.feito)return void openCup(cupId)}
 }catch{}
 cupTimer=setTimeout(watchCup,500)
}
