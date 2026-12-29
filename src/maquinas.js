// Partidas entre motores: o que há para baixar, quanto trazer e o que já está no computador.
const machineDate=d=>d.split('-').reverse().join('/')
async function showMachines(){
 const box=$('machines');if(!box)return
 let d
 try{d=await ask('maquinas')}catch(e){box.innerHTML='<div class="bad">'+esc(e.message)+'</div>';return}
 if(!$('machines'))return
 box.innerHTML='<div class="machines">'+d.fontes.map((f,i)=>{
  const b=baseList.find(b=>b.id===f.base)
  return '<div><b>'+f.nome+'</b><small>'+f.nota+'</small>'+(b?'<small>'+count(b.total)+' partidas, '+bigSize(b.tamanho)+(b.contagem?', só a contagem dos lances':'')+'. De '+machineDate(b.baixada)+'.</small>':'')+'<div class="row"><button class="secondary" data-fetch="'+i+'" data-job>'+(b?'Atualizar':f.padrao?'Baixar '+count(f.padrao):'Baixar todas')+'</button><button data-choose="'+i+'" data-job>Escolher</button></div></div>'
 }).join('')+'</div><small>As partidas vêm do site de cada grupo de testes. A abertura costuma ser imposta por quem organiza: os primeiros lances mostram a escolha do livro, não a do motor.</small>'
 for(const x of box.querySelectorAll('[data-fetch]'))x.onclick=()=>{const f=d.fontes[+x.dataset.fetch],b=baseList.find(b=>b.id===f.base);run('maquinas-baixar',{fonte:f.id,limite:b?.limite||null})}
 for(const x of box.querySelectorAll('[data-choose]'))x.onclick=()=>chooseMachines(d,d.fontes[+x.dataset.choose])
 drawTask()
}
function chooseMachines(d,f){
 const now=baseList.find(b=>b.id===f.base)?.limite||(f.padrao?{tipo:'partidas',valor:f.padrao}:{tipo:'tudo'}),kinds=['partidas','desde','mb','tudo'],full=f.id!=='fishtest'
 const year=new Date();year.setMonth(year.getMonth()-3)
 modal(f.nome,'<div class="exam">'+options('mKind','Limitar por',['Quantidade','Data','Espaço','Tudo'].slice(0,full?4:3),Math.max(0,kinds.indexOf(now.tipo)))+
  '<label id="mCountBox">Quantas partidas, das mais novas às antigas<input id="mCount" type="number" min="100" max="5000000" step="100" value="'+(now.tipo==='partidas'?now.valor:f.padrao||10000)+'"></label>'+
  '<label id="mSinceBox">Partidas a partir de<input id="mSince" type="date" max="'+new Date().toISOString().slice(0,10)+'" value="'+(now.tipo==='desde'?now.valor:year.toISOString().slice(0,10))+'"></label>'+
  '<label id="mSizeBox">Espaço no disco, em MB<input id="mSize" type="number" min="1" max="100000" step="10" value="'+(now.tipo==='mb'?now.valor:100)+'"></label>'+
  '<p id="mPlan" role="status"></p><div class="bad" id="mErr" role="alert"></div><button class="primary" id="mGo">Baixar</button></div>')
 let wait,turn=0
 const read=()=>{
  const tipo=kinds[+$('mKind').value]
  return tipo==='tudo'?{tipo}:tipo==='desde'?{tipo,valor:$('mSince').value}:{tipo,valor:Math.round(+$(tipo==='mb'?'mSize':'mCount').value)}
 }
 const tell=(n,size,only)=>{$('mPlan').innerHTML='<b>'+(n?'Cerca de '+count(n)+' partidas, ':'')+bigSize(size)+' no disco</b>'+(only?'<small>Acima de '+count(d.teto)+' partidas fica só a contagem dos lances: o explorador funciona, mas as partidas não abrem.</small>':'')}
 const show=()=>{
  const l=read(),mine=++turn;clearTimeout(wait)
  $('mCountBox').hidden=l.tipo!=='partidas';$('mSinceBox').hidden=l.tipo!=='desde';$('mSizeBox').hidden=l.tipo!=='mb';$('mErr').textContent=''
  if(l.tipo==='partidas')return tell(0,l.valor*(l.valor>d.teto?d.porContagem:d.porPartida),l.valor>d.teto)
  if(l.tipo==='mb'){const n=Math.floor(l.valor*1e6/d.porPartida),only=n>d.teto;return tell(only?Math.floor(l.valor*1e6/d.porContagem):n,l.valor*1e6,only)}
  // Data e tudo dependem do que o site publicou: a conta precisa perguntar a ele.
  $('mPlan').textContent='Consultando o site…'
  wait=setTimeout(async()=>{
   try{const p=await ask('maquinas-plano',{fonte:f.id,limite:l});if(mine===turn&&$('mPlan'))tell(p.partidas,p.ocupa,p.contar)}
   catch(e){if(mine===turn&&$('mPlan')){$('mPlan').textContent='';$('mErr').textContent=e.message}}
  },500)
 }
 $('mKind').onchange=show;$('mCount').oninput=$('mSince').oninput=$('mSize').oninput=show;show()
 $('mGo').onclick=async()=>{
  const l=read()
  if(l.tipo==='desde'&&!l.valor)return $('mSince').focus()
  if(l.tipo==='partidas'&&!(l.valor>=100&&l.valor<=5000000)||l.tipo==='mb'&&!(l.valor>=1&&l.valor<=100000)){$('mErr').textContent='Informe um número dentro do limite.';return}
  turn++;closeModal();run('maquinas-baixar',{fonte:f.id,limite:l})
 }
}
