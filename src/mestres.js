// Partidas de grandes mestres, por jogador ou por abertura, da PGN Mentor. O que já está nas outras bases não entra de novo.
let masterList=null
// Quem jogou antes de existir rating quase não aparece nas coleções escolhidas por rating.
const classics=['Morphy','Capablanca','Alekhine','Fischer','Tal','Petrosian','Spassky','Botvinnik']
const packNames=new Map()
// O site escreve os lances de cada abertura. O nome sai da mesma tabela do resto do programa.
function packMoves(p){return (p.lances||'').split(',')[0].replace(/\d+\.+/g,' ').trim().split(/\s+/).filter(Boolean)}
function packName(p){
 if(p.tipo==='jogador'||ingles)return p.nome
 if(!packNames.has(p.id)){
  opening()
  if(typeof openingData.names==='string')openingData.names=openingData.names.split('|')
  if(!openingAt.size)for(const row of openingData.positions.split('|')){const [key,i]=row.split(' ');openingAt.set(key,parseInt(i,36))}
  const b=new Chess(start);let found
  for(const m of packMoves(p)){if(!b.move(m))break;found=openingAt.get(positionKey(b))??found}
  packNames.set(p.id,found==null?p.nome:openingData.names[found].slice(3))
 }
 return packNames.get(p.id)
}
const packLine=p=>(p.lances||'').replace(/\b([KQRBN])(?=[a-h1-8x])/g,m=>local(m+'a1')[0])
// Os arquivos cujos lances são os do tabuleiro, do mais específico ao mais geral.
function packsHere(){
 if(isCasa(base)||base!==start||!at)return []
 const line=path.slice(1,at+1).map(n=>n.san.replace(/[+#]/g,''))
 return masterList.filter(p=>p.tipo==='abertura'&&!/,/.test(p.lances)).map(p=>[p,packMoves(p)]).filter(([,m])=>m.length&&m.length<=line.length&&m.every((s,i)=>s.replace(/[+#]/g,'')===line[i])).sort((a,b)=>b[1].length-a[1].length).map(x=>x[0]).slice(0,3)
}
async function showMasters(){
 const box=$('masters')
 box.innerHTML='<p>Consultando a PGN Mentor…</p>'
 try{masterList=(await ask('mestres')).arquivos}
 catch(e){masterList=null;box.innerHTML='<div class="bad">'+esc(e.message)+'</div><button class="secondary" id="showMasters">Tentar de novo</button>';$('showMasters').onclick=showMasters;return}
 if(!box.isConnected)return
 box.innerHTML='<input type="search" id="masterFind" placeholder="Jogador ou abertura" aria-label="Procurar jogador ou abertura"><div id="masterRows"></div><small>Partidas reunidas pela PGN Mentor, pgnmentor.com. As que você já tem em outra base não entram de novo.</small>'
 const plain=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
 const row=p=>'<div><span><b>'+esc(packName(p))+'</b><small>'+(p.lances?esc(packLine(p))+' · ':'')+count(p.n)+' partidas'+(p.tenho?' · '+(p.tenho.novas?count(p.tenho.novas)+' novas para você':'você já tinha todas'):'')+'</small></span><button data-pack="'+masterList.indexOf(p)+'" data-job="'+(p.tenho?'done':'')+'">'+(p.tenho?'Baixado':'Baixar')+'</button></div>'
 const group=(title,list)=>list.length?'<h4>'+title+'</h4><div class="bases">'+list.map(row).join('')+'</div>':''
 let most=12
 const draw=()=>{
  const words=plain($('masterFind').value).split(/\s+/).filter(Boolean)
  if(!words.length)$('masterRows').innerHTML=group('Baixados',masterList.filter(p=>p.tenho))+group('Abertura no tabuleiro',packsHere().filter(p=>!p.tenho))+group('Clássicos',classics.map(c=>masterList.find(p=>p.id==='players/'+c)).filter(p=>p&&!p.tenho))
  else{
   const list=masterList.filter(p=>{const t=plain(p.nome+' '+packName(p)+' '+p.id);return words.every(w=>t.includes(w))})
   $('masterRows').innerHTML=list.length?group('Jogadores',list.filter(p=>p.tipo==='jogador').slice(0,most))+group('Aberturas',list.filter(p=>p.tipo==='abertura').slice(0,most))+(list.length>most?'<button id="moreMasters">Mostrar mais</button>':''):'<p>Nada encontrado.</p>'
   if($('moreMasters'))$('moreMasters').onclick=()=>{most+=60;draw()}
  }
  for(const b of $('masterRows').querySelectorAll('[data-pack]'))b.onclick=()=>run('mestres-baixar',{id:masterList[+b.dataset.pack].id})
  drawTask()
 }
 $('masterFind').oninput=()=>{most=12;draw()};draw()
}
