// Convite para um amigo: um link que ele abre no navegador, sem conta. O servidor (clube.py) confere os lances e guarda o relógio.
const friendPaces=[[3,2],[5,0],[5,3],[10,0],[15,10],[30,0]]
const mailDays=[1,2,3,5,7,10,14],guardText=who=>'Esta posição é da sua partida com '+who+', combinada sem motor. A análise dela volta quando a partida acabar.'
const askJudge=(what,extra={})=>ask('jogar',{'o que':what,...extra})
let judge=null
async function openInvite(){
 if(room?.convite)return showInvite()
 try{judge=await askJudge('convites')}catch(e){return modal('Convidar um amigo','<p>'+esc(e.message)+'</p>')}
 const c=cfg.invite||{},far=judge.servidor
 modal('Convidar um amigo','<div id="invite"><p>O Seadevil cria um link. Seu amigo abre no celular ou no computador e joga pelo navegador, sem conta e sem instalar nada.</p>'+
  options('inviteKind','Quando',['Agora, com relógio','Por correspondência'],c.kind||0,['','Dias por lance. Ninguém precisa ficar conectado'],[icon('Timer'),icon('Mail')])+
  '<div id="mailBox">'+options('mailDays','Prazo de cada lance, em dias',mailDays.map(String),c.days??2)+options('mailHelp','Motor de análise',['Sem motor','Liberado para os dois'],c.help||0)+'</div>'+
  options('invitePace','Ritmo',friendPaces.map(p=>p.join(' + ')),c.pace??3)+
  options('inviteSide','Suas peças',['Sortear','Brancas','Pretas'],0,[],[icon('RefreshCw'),piece('k','w'),piece('k','b')])+
  '<label>Seu nome, como ele vai ver<input id="inviteName" maxlength="24" autocomplete="off" spellcheck="false" value="'+esc(judge.nome)+'"></label>'+
  '<div class="bad" id="inviteErr" role="alert"></div><button class="primary" id="makeInvite">Criar convite</button>'+
  '<details id="judgeBox"><summary>Servidor de convites: '+(far?esc(far.replace(/^https?:\/\//,'')):'ensaio neste computador')+'</summary><div><p>'+
  (far?'As partidas passam por este servidor. Deixe o endereço vazio para voltar ao ensaio.':'Sem servidor na internet, o link só abre <b>neste computador</b>. Serve para experimentar: abra-o em outra janela e jogue os dois lados.')+'</p>'+
  '<label>Endereço<input id="judgeSite" autocomplete="off" spellcheck="false" placeholder="https://" value="'+esc(far)+'"></label>'+
  '<label>Chave de quem convida<input id="judgeKey" type="password" autocomplete="off" placeholder="'+(judge.chave?'Guardada no chaveiro do sistema':'sdv_…')+'"></label><button class="secondary" id="judgeSave">Conferir e guardar</button></div></details>'+
  '<small id="inviteNote"></small></div>')
 $('inviteKind').onchange=()=>{
  const mail=!!+$('inviteKind').value
  $('mailBox').hidden=!mail;$('invitePace').parentElement.hidden=mail
  $('inviteNote').textContent=mail?'Cada um joga quando puder. O amigo entra pelo link a qualquer hora, e quem perde o prazo do lance perde a partida.':'Até a partida acabar, o Seadevil desliga os motores, as bases, as tabelas de finais e o professor.'
 }
 $('inviteKind').onchange()
 $('makeInvite').onclick=async()=>{
  const [minutos,incremento]=friendPaces[+$('invitePace').value]
  $('inviteErr').textContent='';$('makeInvite').disabled=true
  const mail=!!+$('inviteKind').value,days=+$('mailDays').value,help=+$('mailHelp').value
  cfg.invite={pace:+$('invitePace').value,kind:+mail,days,help};put('cfg',cfg)
  if(mail){
   try{const d=await askJudge('corresponder',{dias:mailDays[days],ajuda:!!help,cor:['random','white','black'][+$('inviteSide').value],nome:$('inviteName').value});return showMail(d.link)}catch(e){fail(e,'inviteErr')}
   if($('makeInvite'))$('makeInvite').disabled=false
   return
  }
  try{await askJudge('convidar',{minutos,incremento,cor:['random','white','black'][+$('inviteSide').value],nome:$('inviteName').value})}catch(e){fail(e,'inviteErr')}
  if($('makeInvite'))$('makeInvite').disabled=false
 }
 $('inviteName').onkeydown=e=>{if(e.key==='Enter')$('makeInvite').click()}
 $('judgeSave').onclick=async()=>{
  $('inviteErr').textContent='';$('judgeSave').disabled=true
  try{await askJudge('servidor',{endereco:$('judgeSite').value,chave:$('judgeKey').value});say('Servidor de convites guardado.');return openInvite()}catch(e){fail(e,'inviteErr')}
  if($('judgeSave'))$('judgeSave').disabled=false
 }
 if(!judge.nome)$('inviteName').focus()
}
// O link pronto. Fechar esta janela não desfaz o convite: ele continua na barra ao lado do tabuleiro.
function showInvite(){
 const c=room.convite
 modal('Convite pronto','<div id="inviteReady"><p>Mande este link ao seu amigo. O primeiro que entrar ocupa o lugar.</p><div class="linkRow"><input id="inviteLink" readonly aria-label="Link do convite" value="'+esc(c.link)+'"><button class="primary" id="inviteCopy" data-i="Copy">Copiar link</button></div>'+
  (c.ensaio?'<p class="soft">É um ensaio: este link só abre neste computador. Abra-o em outra janela para jogar os dois lados.</p>':'')+
  '<p class="soft">Deixe o Seadevil aberto. Você pode fechar esta janela e analisar enquanto espera. O tabuleiro abre sozinho quando ele entrar.</p><button class="secondary" id="inviteDrop">Cancelar convite</button></div>')
 $('inviteCopy').onclick=()=>copyInvite($('inviteLink'));$('inviteLink').onfocus=()=>$('inviteLink').select()
 $('inviteDrop').onclick=dropInvite
}
async function copyInvite(box){say(await copyText(room?.convite?.link||'',box)?'Link copiado. Agora é só colar na conversa com seu amigo.':'Não foi possível copiar. Selecione o link e copie.')}
const dropInvite=()=>askJudge('desistir').then(()=>say('Convite cancelado.')).catch(e=>say(e.message))
let invited=false
function inviteUI(){
 const c=room?.convite
 $('inviteBar').hidden=!c||liveOn()
 if(c)$('inviteText').textContent=c.conectado?c.ritmo+(c.ensaio?' · ensaio neste computador':'')+'. Você pode analisar enquanto espera.':'Sem conexão com o servidor de convites. Tentando de novo…'
 if(invited&&!c){
  if($('inviteReady'))closeModal()
  if(!liveOn()&&!room?.jogo&&room?.aviso)say(room.aviso)
 }
 // O link aparece assim que o servidor confirma.
 if(c&&!invited&&$('modal').open&&$('invite'))showInvite()
 invited=!!c
}
// ---- Por correspondência ----
let leftMail='',mailQuiet=''
const mailList=()=>room?.cartas||[]
const nDays=n=>n===1?'1 dia':n+' dias'
function showMail(link){
 const local=/^http:\/\/127/.test(link)
 modal('Convite por correspondência','<div id="mailReady"><p>Mande este link ao seu amigo. Ele entra quando quiser, nos próximos 14 dias.</p><div class="linkRow"><input id="mailLink" readonly aria-label="Link do convite" value="'+esc(link)+'"><button class="primary" id="mailCopy" data-i="Copy">Copiar link</button></div>'+
  (local?'<p class="soft">É um ensaio: este link só abre neste computador, com o Seadevil aberto.</p>':'<p class="soft">Pode fechar o Seadevil: a partida espera no servidor.</p>')+'<button class="secondary" id="mailSee">Ver minhas partidas</button></div>')
 $('mailCopy').onclick=()=>copyMail(link,$('mailLink'));$('mailLink').onfocus=()=>$('mailLink').select();$('mailSee').onclick=openMail
}
const copyMail=async(text,box,done='Link copiado. Agora é só colar na conversa com seu amigo.')=>say(await copyText(text,box)?done:'Não foi possível copiar.')
function mailState(c){
 if(c.situacao==='created')return 'Esperando seu amigo entrar'
 if(c.situacao==='started')return (c.minha?'Sua vez':'Vez de '+c.rival)+' · '+(c.falta?'restam '+dayText(c.falta*1000):'conferindo o prazo')
 return c.situacao==='aborted'?'Cancelada':!c.venceu?'Empate':c.venceu===c.cor?'Você venceu':'Você perdeu'
}
function openMail(){
 modal('Partidas por correspondência','<div id="mailPanel"><div class="bad" id="mailErr" role="alert"></div><div id="mailRows"></div><button class="primary" id="mailNew" data-i="Mail">Convidar um amigo</button></div>')
 $('mailNew').onclick=()=>{cfg.invite={...cfg.invite,kind:1};openInvite()}
 drawMail()
}
function drawMail(){
 const box=$('modal').open&&$('mailRows');if(!box)return
 const list=mailList(),html=list.length?'<div class="bases">'+list.map((c,i)=>{
  const wait=c.situacao==='created',over=!wait&&c.situacao!=='started',extra=[c.empate&&'propõe empate',c.revanche&&'quer revanche',c.novas&&(c.novas===1?'1 mensagem nova':c.novas+' mensagens novas'),c.sem_rede&&'sem conexão com o servidor agora'].filter(Boolean).join(' · ')
  return '<div class="mail'+(c.minha?' mine':'')+'"><span><b>'+esc(c.rival||'Convite aberto')+'</b><small>'+esc(mailState(c))+'</small><small>'+[nDays(c.dias)+' por lance',c.ajuda?'motor liberado':'sem motor',!wait&&c.lances+(c.lances===1?' lance':' lances'),c.ensaio&&'ensaio'].filter(Boolean).join(' · ')+'</small>'+(extra?'<small class="news">'+esc(extra)+'</small>':'')+'</span>'+
   (wait?'<button data-mail-copy="'+i+'">Copiar link</button><button data-mail-drop="'+i+'">Cancelar</button>':'<button data-mail-open="'+i+'"'+(c.minha?' class="primary"':'')+'>'+(over?'Ver':c.minha?'Jogar':'Abrir')+'</button>'+(over?'<button data-mail-drop="'+i+'">Tirar</button>':''))+'</div>'}).join('')+'</div>':'<p class="soft">Nenhuma partida ainda. Convide um amigo: cada um joga quando puder.</p>'
 if(box.was===html)return
 box.was=html;box.innerHTML=html
 const each=(kind,run)=>{for(const b of box.querySelectorAll('[data-mail-'+kind+']'))b.onclick=()=>run(list[+b.getAttribute('data-mail-'+kind)],b)}
 each('copy',c=>copyMail(c.link));each('open',c=>openLetter(c.id))
 each('drop',async(c,b)=>{b.disabled=true;$('mailErr').textContent='';try{await askJudge('tirar carta',{id:c.id})}catch(e){fail(e,'mailErr')}b.disabled=false})
}
async function openLetter(id){
 try{if(live?.id!==id){if(live||past)await dropLive();leftMail='';await askJudge('carta',{id})}closeModal()}catch(e){$('mailErr')?fail(e,'mailErr'):say(e.message)}
}
// Sair sem terminar: o tabuleiro fica livre, e a posição não vai para a análise.
async function leaveMail(){
 if(!liveOn()||!live.mail)return
 leftMail=live.id;live=past=null
 // A partida já está na lista: não vira mais um estudo.
 path=[node()];at=0;base=start;setup()
 try{await act('fechar')}catch(e){say(e.message)}
}
function mailUI(){
 drawMail()
 const mine=mailList().filter(c=>c.minha||c.empate||c.revanche||c.novas),c=mine[0],key=mine.map(c=>[c.id,c.lances,c.empate,c.revanche,c.novas].join()).join('|')
 $('mailBar').hidden=!c||!!live||!!past||mode==='play'&&!ended||key===mailQuiet||!!drill||!!quiz||!!puzzle||!!trial||!!duel
 if(!c)return
 mailUI.key=key;mailUI.id=c.id
 $('mailTitle').textContent=c.minha?'Sua vez contra '+c.rival:c.empate?c.rival+' propõe empate':c.revanche?c.rival+' quer revanche':'Mensagem de '+c.rival
 $('mailText').textContent=(c.minha?mailState(c).split(' · ')[1].replace(/^./,x=>x.toUpperCase())+'. ':'')+(mine.length>1?'Há mais '+(mine.length-1)+' esperando você.':'')
 $('mailAll').hidden=mine.length<2
}
$('mailOpen').onclick=()=>openLetter(mailUI.id)
$('mailAll').onclick=openMail
$('mailHide').onclick=()=>{mailQuiet=mailUI.key;mailUI()}
$('liveLater').onclick=()=>leaveMail().then(()=>say('Partida guardada. Ela está em Jogar, Partidas por correspondência.'))
$('liveNote').onclick=()=>{
 const c=mailList().find(c=>c.id===live?.id),last=path.at(-1)
 if(!c)return
 copyMail((path.length>1&&computer()?'Joguei '+local(last.san)+'. É a sua vez':'Nossa partida de xadrez')+': '+c.link,null,'Recado copiado. Cole na conversa com seu amigo.')
}
// Com motor liberado, a partida vira análise e continua guardada na lista.
$('liveStudy').onclick=async()=>{
 if(!liveOn()||!room.jogo?.ajuda)return
 leftMail=live.id;live=past=null;mode='analysis';power=true
 try{await act('fechar')}catch(e){say(e.message)}
 go(at)
}
$('barCopy').onclick=()=>copyInvite()
$('barDrop').onclick=dropInvite
