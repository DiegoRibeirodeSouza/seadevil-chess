// Um defeito na tela vai para o registro local do programa, que a pessoa pode copiar em Ajuda, Diagnóstico.
let told=0
function tellFault(text){
 if(!dados||told++>8)return
 fetch('/dados',{method:'POST',headers:{'Content-Type':'application/json','X-Gambito':dados},body:JSON.stringify({acao:'falha',texto:String(text).slice(0,1400)})}).catch(()=>{})
}
globalThis.addEventListener?.('error',e=>tellFault(e.error?.stack||e.message))
globalThis.addEventListener?.('unhandledrejection',e=>{if(e.reason?.name!=='AbortError')tellFault(e.reason?.stack||e.reason)})
// Onde ficam estudos, preferências e o progresso dos exercícios: no disco, em estudo.sqlite, junto com o resto.
// O navegador guarda uma cópia, que vale quando a página é aberta sem o programa ou quando a gravação falha.
// O tabuleiro em andamento muda a cada lance e fica só no navegador, para não atrasar a navegação.
const onDisk=['cfg','lib','recent','solved','finais','caderno'],vault=new Map()
function readLocal(k){try{return JSON.parse(localStorage.getItem('gambito1.'+k))}catch{return null}}
function writeLocal(k,text){try{localStorage.setItem('gambito1.'+k,text);return true}catch{return false}}
// Junta o que outra janela gravou com o que mudou aqui, a partir do que as duas tinham em comum (`was`).
// O que uma apagou continua apagado, a não ser que a outra tenha mudado o mesmo estudo. Mudado nas duas, ficam os dois.
// Sem `was` não dá para saber quem apagou: na dúvida, nada se perde.
// Caderno da página de início: cada posição vista uma vez, com a anotação mais nova.
function mergeNotebook(a,b){
 const notes=new Map()
 for(const n of [...a?.notas||[],...b?.notas||[]]){const old=notes.get(n.marca);if(!old||(n.mexida||0)>=(old.mexida||0))notes.set(n.marca,n)}
 return {...a,...b,vistos:[...new Set([...a?.vistos||[],...b?.vistos||[]])],notas:[...notes.values()]}
}
function mergeKept(k,theirs,mine,was=null){
 if(k==='caderno')return mergeNotebook(theirs,mine)
 if(k==='solved')return [...new Set([...theirs||[],...mine||[]])]
 if(k==='finais'){const all={...theirs};for(const [id,l] of Object.entries(mine||{}))all[id]=[...new Set([...all[id]||[],...l])];return all}
 if(k==='cfg'&&was&&theirs&&mine){
  const all={...theirs}
  for(const f of new Set([...Object.keys(mine),...Object.keys(was)]))if(JSON.stringify(mine[f])!==JSON.stringify(was[f])){if(f in mine)all[f]=mine[f];else delete all[f]}
  return all
 }
 if(k!=='lib'&&k!=='recent')return mine
 const key=s=>k==='lib'&&s.currentId||studyKey(s),same=s=>s&&s.gameName+'|'+studyKey(s)
 const old=new Map((was||[]).map(s=>[key(s),same(s)])),there=new Map((theirs||[]).map(s=>[key(s),s])),all=[]
 for(const s of mine||[]){
  const id=key(s),other=there.get(id),changed=old.get(id)!==same(s)
  there.delete(id)
  if(!other){if(changed)all.push(s);continue}
  all.push(same(other)===same(s)||changed?s:other)
  if(k==='lib'&&changed&&same(other)!==same(s)&&old.get(id)!==same(other))all.push({...other,currentId:'',gameName:(other.gameName||'Estudo').slice(0,75)+' (outra janela)'})
 }
 for(const [id,s] of there)if(old.get(id)!==same(s))all.push(s)
 const ids=new Set(all.map(s=>s.currentId))
 let n=Date.now()
 for(const s of all)if(k==='lib'&&!s.currentId){while(ids.has(String(n)))n++;s.currentId=String(n);ids.add(s.currentId)}
 return k==='recent'?all.slice(0,8):all
}
function dropLocal(k){try{localStorage.removeItem('gambito1.'+k)}catch{}}
// O que ainda não chegou ao disco, com a versão do disco de onde partiu. Sem versão conhecida, vale -1.
const owed=new Map(Object.entries(dados&&readLocal('pendente')||{}))
function owe(k,rev){if(owed.get(k)===rev)return;rev==null?owed.delete(k):owed.set(k,rev);writeLocal('pendente',JSON.stringify(Object.fromEntries(owed)))}
// A cópia local só serve inteira. Se não couber, sai, para uma cópia velha nunca passar por nova.
function mirror(k,text,rev){const ok=writeLocal(k,text);if(!ok)dropLocal(k);owe(k,ok?rev:null);return ok}
// Uma mudança daqui que ainda não foi gravada não dá lugar à da outra janela: na próxima gravação as duas se juntam.
const otherTabs=dados&&typeof BroadcastChannel==='function'?new BroadcastChannel('gambito-guarda'):null
if(otherTabs)otherTabs.onmessage=({data:{k,text,rev}})=>{const s=vault.get(k);if(s&&!s.busy&&s.text===s.was&&rev>s.rev){Object.assign(s,{text,rev,was:text});freshen(k)}}
// A janela aberta passa a usar o que a outra gravou: preferências novas e a lista de estudos na tela.
function freshen(k){
 if(k==='cfg')Object.assign(cfg,get('cfg',{}))
 else if((k==='lib'||k==='recent')&&view==='estudos'&&!picking&&!$('modal').open)library()
}
let keepWarned=false
async function ship(k){
 const s=vault.get(k)
 if(s.busy){s.again=true;return}
 s.busy=true
 try{
  do{
   s.again=false
   const sent=s.text
   const r=await fetch('/guardar',{method:'POST',headers:{'Content-Type':'application/json','X-Gambito':dados,'X-Chave':k,'X-Versao':String(s.rev)},body:sent})
   if(!r.ok)throw Error()
   const d=await r.json()
   if(d.erro)throw Error(d.erro)
   s.rev=d.versao
   // O que mudou durante o envio passa a partir da versão que acabou de ser gravada.
   if(s.again&&owed.has(k))owe(k,s.rev)
   // Outra janela gravou antes. Junta as duas e grava de novo.
   if(d.valor!=null&&d.valor!==s.text){s.text=JSON.stringify(mergeKept(k,JSON.parse(d.valor),JSON.parse(s.text),s.was&&JSON.parse(s.was)));s.again=s.text!==d.valor;s.was=d.valor;freshen(k)}
   else s.was=d.valor??sent
  }while(s.again)
  mirror(k,s.text,null);keepWarned=false;otherTabs?.postMessage({k,text:s.text,rev:s.rev})
 }catch{
  setTimeout(()=>ship(k),30000)
  if(!keepWarned){keepWarned=true;say('Não foi possível gravar no disco. '+(owed.has(k)?'A cópia ficou neste navegador e será gravada depois.':'Deixe o Seadevil aberto: vou tentar de novo.'))}
 }
 finally{s.busy=false}
}
function get(k,d){
 const s=vault.get(k)
 if(s)try{return JSON.parse(s.text)??d}catch{return d}
 return readLocal(k)??d
}
function put(k,d){
 const text=JSON.stringify(d),s=vault.get(k)
 if(s){s.text=text;mirror(k,text,s.rev);ship(k);return true}
 if(writeLocal(k,text)){if(dados&&onDisk.includes(k))owe(k,-1);return true}
 // Sem espaço no navegador: a cópia do que já está no disco dá lugar ao tabuleiro em andamento.
 for(const c of ['recent','lib'])if(vault.has(c)&&!owed.has(c)){dropLocal(c);if(writeLocal(k,text))return true}
 say('Armazenamento indisponível. Exporte seu PGN.');return false
}
if(dados&&guardado){
 const met=!!readLocal('disco')
 for(const k of onDisk){
  const [rev,text]=guardado[k]||[0,'null'],mine=readLocal(k),theirs=JSON.parse(text)
  // Primeira vez deste navegador: os estudos dele se juntam aos do disco. As preferências do disco prevalecem.
  // Uma gravação que ficou pela metade vale inteira se ninguém mexeu no disco depois. Senão as duas se juntam.
  const late=owed.has(k)
  const value=theirs==null||mine!=null&&owed.get(k)===rev?mine:mine==null||met&&!late?theirs:late||k!=='cfg'?mergeKept(k,theirs,mine):theirs
  vault.set(k,{rev,was:text,text:JSON.stringify(value),busy:false,again:false})
  if(value!=null&&JSON.stringify(value)!==text){mirror(k,JSON.stringify(value),rev);setTimeout(()=>ship(k),0)}
 }
 writeLocal('disco','1')
}
