// O que o professor faz além da partida aberta: mostra as estatísticas, abre aberturas, propõe treinos e joga uma partida-aula.
const statPlaces={pontos_fortes_e_fracos:['raiox','statVerdict'],vantagem:['raiox','statLead'],resistencia:['raiox','statHold'],castigo_dos_erros:['raiox','statPunish'],erro_em_sequencia:['raiox','statChain'],lance_unico:['raiox','statOnly'],
 conclusoes:['resumo','statSigns'],resultados:['resumo','statPies'],rating:['resumo','statRating'],precisao_no_tempo:['resumo','statPhases'],partidas_por_mes:['resumo','statMonths'],
 qualidade_dos_lances:['lances','statMoves'],mapa_das_pecas:['lances','statMap'],igual_ao_motor:['lances','statMachine'],tempo_por_lance:['lances','statClock'],pensar_e_acertar:['lances','statThink'],estilo:['lances','statStyle'],como_terminam:['lances','statEnds'],roque:['lances','statCastle'],finais:['lances','statFinals'],
 aberturas:['aberturas','statOpenings'],variacao_de_aberturas:['aberturas','statVariety'],album_de_aberturas:['aberturas','statAlbum'],hora_do_dia:['habitos','statHour'],dia_da_semana:['habitos','statDay'],partidas_seguidas:['habitos','statOrder'],depois_do_resultado:['habitos','statAfter'],forca_do_adversario:['habitos','statRival']}
const backToTutor=()=>{closePage();if(pane!=='tutor')showPane('tutor')}
const teacherNote=text=>'<aside class="teacherNote"><small>'+icon('BrainCircuit')+'Recado do professor</small>'+tutorText(text)+'<button class="secondary" data-i="BrainCircuit">Voltar à conversa</button></aside>'

// --- Plano de treino: fica na página Treino até a pessoa tirar ---
const planKinds={erros:'Meus erros',tatica:'Tática',repertorio:'Repertório',final:'Final',corrida:'Corrida contra o relógio',coordenadas:'Coordenadas',abertura:'Raio-x da abertura',partida:'Rever uma partida',jogar:'Jogar uma posição'}
const plan=()=>get('plano',null)
function planTitle(t){
 return t.tipo==='tatica'&&themes[t.tema]?planKinds.tatica+': '+themes[t.tema].toLowerCase():t.tipo==='final'?planKinds.final+': '+(endings.find(e=>e.id===t.final)?.name||'').toLowerCase():
  t.tipo==='jogar'&&t.abertura?'Jogar contra a máquina: '+t.abertura:(t.tipo==='repertorio'||t.tipo==='abertura')&&t.abertura?planKinds[t.tipo]+': '+t.abertura:planKinds[t.tipo]
}
async function startPlan(i){
 const p=plan(),t=p?.treinos[i];if(!t)return
 if(busyLive())return
 const was=quiz,done=()=>{const now=plan();if(now?.treinos[i]){now.treinos[i].aberto=dayKey();put('plano',now)}}
 try{
  if(t.tipo==='erros'){
   await loadErrors();const active=errorList.filter(e=>!e.cartao?.fora),today=dueToday(errorList)
   if(!active.length)return say('Os erros ainda não foram separados. Examine as partidas em Meus erros.')
   startDeck((today.length?today:active).slice(0,20))
  }else if(t.tipo==='tatica')await startTactics(t.tema||'')
  else if(t.tipo==='repertorio'){await loadStudy();if(!repPositions(t.cor||'').length)return say('O repertório ainda está vazio.');startRep(t.cor||'',true,t.abertura||'');if(!quiz)return}
  else if(t.tipo==='final')startEnding(t.final)
  else if(t.tipo==='corrida')await startRace([0,3,5].includes(t.minutos)?t.minutos:3)
  if((t.tipo==='tatica'||t.tipo==='corrida')&&(!quiz||quiz===was))return
  if(t.tipo==='coordenadas')openCoords()
  else if(t.tipo==='abertura')await openXray(t.cor,t.abertura)
  else if(t.tipo==='partida'){await openGame({base:t.base,id:t.partida});if(t.meio_lance&&path[t.meio_lance])go(t.meio_lance)}
  else if(t.tipo==='jogar')beginMatch(t)
  done()
 }catch(e){say(e.message)}
}
function drawPlan(){
 const box=$('teacherPlan'),p=plan();if(!box)return
 box.hidden=!p?.treinos?.length;if(box.hidden){box.innerHTML='';return}
 box.innerHTML='<h2>'+icon('BrainCircuit')+esc(p.titulo||'Plano do professor')+'</h2>'+(p.recado?tutorText(p.recado):'')+'<ol class="planList">'+p.treinos.map((t,i)=>'<li><div><b>'+esc(planTitle(t))+'</b><p>'+esc(t.motivo)+'</p>'+(t.aberto?'<small>Aberto em '+plainDay(t.aberto)+'</small>':'')+'</div><button class="'+(t.aberto?'secondary':'primary')+'" data-plan="'+i+'">'+(t.aberto?'Repetir':'Começar')+'</button></li>').join('')+'</ol><div class="row"><button class="secondary" id="planTutor" data-i="BrainCircuit">Falar com o professor</button><button class="secondary" id="planDrop">Tirar este plano</button></div>'
 decorate()
 for(const x of box.querySelectorAll('[data-plan]'))x.onclick=()=>startPlan(+x.dataset.plan)
 $('planTutor').onclick=backToTutor
 $('planDrop').onclick=()=>{put('plano',null);drawPlan()}
}

// --- Partida-aula: o professor joga de um lado, e pode pedir o lance ao motor na força combinada ---
let match=null
const matchOn=()=>!!match&&match.root===path[0]
function beginMatch(d){
 const side=d.lado==='pretas'?'b':'w',from=d.fen?place({fen:d.fen}).b.fen():start,b=new Chess(from),made=[]
 const line=d.lances?.length?d.lances:!d.fen&&d.abertura?findOpening(d.abertura)?.moves:[]
 if(!line)throw Error('Não achei essa abertura. Mande os lances.')
 for(const x of line){const m=readMove(b,x);if(!m)throw Error('Lance impossível: '+x);made.push(coord(m))}
 if(b.game_over())throw Error('Nessa posição a partida já acabou.')
 const level=strength(d.forca??1700),foe=d.adversario==='professor'
 cancelReview();stopAuto();closeModal();endShow(false);endLesson();haltDuel();clearClocks()
 if(quiz)quitQuiz();if(deck)endDeck();if(ending)quitEnding()
 remember();if(view)hidePage()
 setup(from,made.map(obj),{mode:foe?'analysis':'play',power:false,human:side,level,rival:'',flip:side==='b',gameName:foe?'Partida com o professor':'Treino contra a máquina',timing:!foe&&d.minutos?{type:'clock',w:d.minutos*6e4,b:d.minutos*6e4,winc:0,binc:0}:!foe?{type:'none'}:null})
 match=foe?{root:path[0],side,level,from:path.length-1}:null
 if(match){path[0].headers={...path[0].headers,White:side==='w'?'Você':'Professor',Black:side==='b'?'Você':'Professor'};lesson={node:path[at],text:'Partida com o professor. Você joga de '+cnl(side)+'.',arrows:[],quiet:true};power=false;remember();render()}
 return {posicao:g.fen(),vez:cnl(g.turn()),lado_da_pessoa:cnl(side),vez_de_quem:g.turn()===side?'pessoa':foe?'professor':'máquina',tabuleiro:picture(g)}
}
// A pessoa jogou quando o professor já não esperava: a conversa do painel avisa, para ele responder.
async function matchMoved(n){
 const mine=match,until=performance.now()+90000
 await new Promise(r=>setTimeout(r,700))
 while(tutor.pensando&&performance.now()<until)await new Promise(r=>setTimeout(r,300))
 if(match!==mine||!matchOn()||path.at(-1)!==n||path[at]!==n||n.seenBy||!tutor.mensagens.some(m=>m.de==='professor'))return
 n.seenBy=true;tutorSend('Joguei '+local(n.san)+'.')
}
const matchReply=(fen,ms,level)=>new Promise(done=>{request(fen,ms,1,d=>{if(d.done)done(d.lines?.[0]?.pv?.[0])},level,-1);setTimeout(done,ms+9000)})

Object.assign(lessons,{
 async mostrarEstatistica(d){
  const spot=statPlaces[d.painel];if(!spot)throw Error('Painel desconhecido.')
  if(live||locked)throw Error(lockText)
  free();closeModal();endShow(false)
  stats.tab=spot[0];if(d.ritmo!=null)stats.pace=d.ritmo==='todos'?'':d.ritmo;if(d.meses!=null)stats.months=statSpans.some(([m])=>m===d.meses)?d.meses:0
  await openStats();if(!myBase()||!$('statBody'))throw Error('A pessoa ainda não trouxe as partidas dela para o Seadevil.')
  const until=performance.now()+12000
  while(performance.now()<until&&view==='estatisticas'&&$('statBody').querySelector('[role=status]'))await new Promise(r=>setTimeout(r,120))
  const box=$(spot[1]);if(view!=='estatisticas')throw Error('A pessoa saiu da página.')
  if(!box?.isConnected)throw Error('Com esse filtro não há partidas suficientes para esse quadro.')
  const note=document.createElement('div');note.innerHTML=teacherNote(String(d.texto||'').slice(0,1200));box.prepend(note.firstChild);box.classList.add('pointed');decorate()
  box.querySelector('.teacherNote button').onclick=backToTutor
  box.scrollIntoView({block:'start'})
  return {na_tela:true,painel:d.painel,o_que_a_pessoa_ve:box.innerText.slice(0,1800),observacao:'A página de estatísticas cobre a conversa. Há um botão para a pessoa voltar. Termine com uma frase curta.'}
 },
 async abertura(d){
  const x=findOpening(d.nome);if(!x)throw Error('Não achei essa abertura. Tente o nome em português, como "Defesa Siciliana, Variante Najdorf".')
  const f=mother(x.name),list=linesOf(f),text=m=>sanLine(new Chess(),m,40)
  if(d.abrir!==false){free();closeModal();endShow(false);endLesson();studyOpening(x,d.cor==='pretas'||!d.cor&&defends(f))}
  return {nome:x.name,eco:x.eco,familia:f,lances:text(x.moves),meio_lances:x.moves.length,na_tela:d.abrir!==false,variantes:list.slice(0,60).map(v=>({nome:v.name,lances:text(v.moves)})),outras_variantes:Math.max(0,list.length-60),observacao:'A lista diz nomes e lances, não diz o que é bom. Confira com avaliar_posicao e compare com aberturas_jogadas e raio_x_da_abertura.'}
 },
 treinos(d){
  if(live||locked)throw Error(lockText)
  const now=plan()
  if(!d.treinos?.length)return {plano:now?{...now,treinos:now.treinos.map(t=>({...t,ja_abriu:!!t.aberto}))}:null,temas_de_tatica:Object.keys(themes),finais:endings.map(e=>({id:e.id,nome:e.name}))}
  free()
  const list=d.treinos.slice(0,8).map((t,i)=>{
   const bad=x=>{throw Error('Treino '+(i+1)+': '+x)}
   if(!planKinds[t.tipo])bad('tipo desconhecido.')
   if(t.tipo==='tatica'&&t.tema&&!themes[t.tema])bad('tema desconhecido. Os temas são: '+Object.keys(themes).join(', ')+'.')
   if(t.tipo==='final'&&!endings.some(e=>e.id===t.final))bad('final desconhecido. Use um destes: '+endings.map(e=>e.id).join(', ')+'.')
   if(t.tipo==='abertura'&&!(t.abertura&&t.cor))bad('faltam a abertura e a cor.')
   if(t.tipo==='partida'&&!(t.base&&t.partida))bad('faltam a base e a partida.')
   const c={...t,motivo:String(t.motivo||'').slice(0,300),cor:{brancas:'w',pretas:'b'}[t.cor]||''}
   if(t.abertura&&t.tipo!=='jogar')c.abertura=family(t.abertura)
   if(t.tipo==='jogar'){
    const b=new Chess(t.fen?place({fen:t.fen}).b.fen():start),moves=t.lances?.length?t.lances:!t.fen&&t.abertura?findOpening(t.abertura)?.moves:[]
    if(!moves)bad('abertura não encontrada.')
    for(const m of moves)if(!readMove(b,m))bad('lance impossível: '+m+'.')
   }
   return c
  })
  put('plano',{titulo:String(d.titulo||'Plano do professor').slice(0,80),recado:String(d.recado||'').slice(0,600),dia:dayKey(),treinos:list})
  closeModal();endShow(false);train('teacherPlan')
  return {na_tela:true,treinos:list.length,observacao:'O plano está na página Treino, com um botão para começar cada um. Termine com uma frase curta.'}
 },
 partidaAula(d){
  free()
  const r=beginMatch(d),prof=d.adversario==='professor'
  return {...r,na_tela:true,observacao:prof?'Jogue com jogar_lance, um lance por vez. Ela espera a resposta da pessoa.':'A partida é contra a máquina do Seadevil. Enquanto ela dura, você não ajuda. Depois, use analisar_partida.'}
 },
 async jogarLance(d){
  free()
  if(!matchOn())throw Error('Não há partida-aula aberta. Comece com montar_partida e adversario "professor".')
  const mine=match,still=()=>{if(live||locked)throw Error(lockText);if(match!==mine||!matchOn())throw Error('A partida-aula saiu da tela.')}
  if(at<path.length-1)go(path.length-1)
  const over=()=>ended?{fim:result(g)||ended,pgn:g.pgn()}:null
  if(over())return over()
  let played=null
  if(g.turn()!==mine.side){
   const fen=g.fen();path[at].seenBy=true
   let m,told={}
   if(d.lance){
    m=readMove(new Chess(fen),d.lance);if(!m)throw Error('Lance impossível nesta posição: '+d.lance+'. FEN: '+fen)
    told=await judgeMove(fen,coord(m))
    if(told.perda_em_peoes>=1.5&&!d.mesmo_assim)return {jogado:false,aviso:'Este lance perde muito. Escolha outro ou, se o erro for de propósito para ensinar, mande de novo com mesmo_assim=true.',...told}
   }else{
    const u=await consult(()=>matchReply(fen,900,mine.level));if(!u)throw Error('O motor não respondeu.')
    m=readMove(new Chess(fen),u)
   }
   still();if(g.fen()!==fen)throw Error('A posição mudou. Chame de novo.')
   move(obj(coord(m)),true);power=false
   played={jogado:true,seu_lance:local(path[at].san)}
  }
  lesson={node:path[at],text:String(d.texto||'').slice(0,1200)||'Sua vez de jogar.',arrows:(d.setas||[]).length?squareList(d.setas,8):[],quiet:true}
  asked={node:path[at],fen:g.fen(),reply:null};remember();render()
  if(over())return {...played,...over()}
  const question=asked,spoke=tutorSpoke,until=performance.now()+Math.max(5,Math.min(50,d.segundos||45))*1000
  while(performance.now()<until){
   still()
   if(question.reply){
    const n=question.reply;n.seenBy=true;const fen=g.fen(),end=over()
    const told=await judgeMove(question.fen,n.m)
    return {...played,pessoa_jogou:local(n.san),...told,posicao:fen,tabuleiro:picture(new Chess(fen)),...(end||{vez:'sua: responda com jogar_lance'})}
   }
   if(tutorSpoke!==spoke)return {...played,pessoa_jogou:null,observacao:'A pessoa escreveu na conversa. Encerre com uma frase curta: a mensagem dela chega em seguida.'}
   await new Promise(r=>setTimeout(r,200))
  }
  return {...played,pessoa_jogou:null,posicao:g.fen(),observacao:'A pessoa ainda pensa. Encerre com uma frase curta: quando ela jogar, você será avisado, ou chame de novo para continuar esperando.'}
 }
})
const boardLesson=lessons.tabuleiro
lessons.tabuleiro=()=>({...boardLesson(),...(matchOn()?{partida_aula:{lado_da_pessoa:cnl(match.side),vez_de_quem:g.turn()===match.side?'pessoa':'professor'}}:{})})
