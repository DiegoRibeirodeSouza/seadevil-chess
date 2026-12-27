// Estudos salvos, recentes, arquivos com várias partidas e cópia de segurança.
function studyKey(s){
 const list=[s.base,s.root.headers||{}],walk=n=>{
  list.push(n.m,n.before,n.note||'',n.nags||[],n.drawings||{},n.clk,n.remainingMs,n.evalTag,n.timeResult,n.agreed,n.kids.length)
  n.kids.forEach(walk)
 }
 walk(s.root);return JSON.stringify(list)
}
function stamp(data){return {...data,date:new Date().toLocaleDateString('pt-BR')}}
// Antes de abrir outro estudo, o atual vai para Recentes se tiver algo que não está salvo.
function keepRecent(next){
 if(!path.length||puzzle||trial||!path[0].kids.length&&blank()||path[0]===next?.root)return
 const now=snapshot(),key=studyKey(now)
 if(forgotten.has(key))return
 if(next&&key===studyKey(next)||get('lib',[]).some(s=>studyKey(s)===key))return
 if(now.gameName==='Estudo da Italiana'&&!now.currentId&&path.length===9&&path.every(n=>n.kids.length<2&&!n.note))return
 const label=now.gameName||opening()[2]
 put('recent',[stamp({...now,clock:null,mode:'analysis',power:true,gameName:label}),...get('recent',[]).filter(s=>studyKey(s)!==key)].slice(0,8))
}
function studyBoard(s){
 try{
  const b=new Chess(s.base)
  let n=s.root
  for(const i of s.choices.slice(0,s.at)){n=n.kids[i];b.move(obj(n.m))}
  return miniBoard(b,n.m,s.flip)
 }catch{return ''}
}
// Apagar tem volta: enquanto a página estiver aberta, Desfazer devolve cada estudo ao seu lugar.
let picking=null,trashed=null
const forgotten=new Set(),studyId=(s,saved)=>(saved?s.currentId+'|'+s.gameName+'|':'')+studyKey(s)
function shelf(list,prefix,saved){
 return '<div class="shelf">'+list.map((s,i)=>{
  const name=esc(s.gameName||'Sem nome'),on=picking?.has(prefix+studyId(s,saved))
  return '<article data-name="'+esc((s.gameName+' '+Object.values(s.root.headers||{}).join(' ')).toLowerCase())+'"'+(on?' class="picked"':'')+'><button class="open" id="'+prefix+i+'"'+(picking?' aria-pressed="'+!!on+'"':'')+'><div class="mini">'+studyBoard(s)+'</div><b>'+name+'</b><small>'+s.choices.length+' lances · '+esc(s.date)+'</small></button>'+
   (picking?'<span class="pick">'+(on?icon('Check'):'')+'</span>':'<button class="remove" id="'+(saved?'del':'gone')+i+'" title="Apagar '+name+'" data-i="Trash2"></button>')+'</article>'
 }).join('')+'</div>'
}
// `pick` traz as marcas dos estudos: a lista de onde vêm e o que os identifica.
function dropStudies(pick){
 const kept={},gone={lib:[],recent:[]}
 for(const [k,prefix] of [['lib','open'],['recent','recent']]){
  const list=get(k,[])
  list.forEach((s,i)=>{if(pick.has(prefix+studyId(s,k==='lib')))gone[k].push([i,s])})
  kept[k]=list.filter(s=>!gone[k].some(([,x])=>x===s))
 }
 const n=gone.lib.length+gone.recent.length
 if(!n){picking=null;library();return say('A lista mudou. Confira os estudos antes de apagar.')}
 for(const k of ['lib','recent'])if(gone[k].length&&!put(k,kept[k]))return
 const all=[...gone.lib,...gone.recent].map(([,s])=>s)
 trashed={gone,n,name:all[0].gameName||'Sem nome',current:all.some(s=>s.currentId&&s.currentId===currentId)?currentId:''}
 // O estudo apagado que ainda está no tabuleiro não volta sozinho para Recentes.
 for(const s of all)forgotten.add(studyKey(s))
 if(trashed.current){currentId='';remember()}
 picking=null;library()
}
function undoDrop(){
 const d=trashed;if(!d)return
 for(const k of ['lib','recent']){
  if(!d.gone[k].length)continue
  const list=get(k,[]),name=s=>k==='lib'?s.currentId:studyKey(s),known=new Set(list.map(name))
  for(const [i,s] of d.gone[k])if(!known.has(name(s)))list.splice(Math.min(i,list.length),0,s)
  put(k,k==='recent'?list.slice(0,8):list)
  for(const [,s] of d.gone[k])forgotten.delete(studyKey(s))
 }
 if(d.current&&!currentId&&path[0]&&d.gone.lib.some(([,s])=>s.currentId===d.current&&studyKey(s)===studyKey(snapshot()))){currentId=d.current;remember()}
 trashed=null;library();say(d.n>1?d.n+' estudos de volta.':'Estudo de volta.')
}
function library(){
 if(busyLive())return
 if(view!=='estudos'){picking=null;trashed=null}
 const lib=get('lib',[]),recent=get('recent',[]),any=lib.length+recent.length
 if(!any)picking=null
 const query=$('find')&&view==='estudos'?$('find').value:''
 page('estudos','Estudos',
 (trashed&&!picking?'<div class="panel undo" role="status"><p>'+(trashed.n>1?trashed.n+' estudos apagados.':'Estudo “'+esc(trashed.name)+'” apagado.')+'</p><button class="secondary" id="undoDrop" data-i="Undo2">Desfazer</button></div>':'')+
 (lib.length?shelf(lib,'open',true):'<p class="panel">Nenhum estudo salvo ainda. Use o marcador ao lado do nome da abertura para guardar o que está no tabuleiro.</p>')+
 (recent.length?'<h3>Recentes, não salvos</h3>'+shelf(recent,'recent',false):'')+
'<small class="soft">'+(dados?'Os estudos ficam neste computador, junto com as suas partidas.':'Os estudos ficam neste navegador.')+' A cópia de segurança guarda todos num arquivo. Para restaurar, abra esse arquivo em Importar.</small>',library,
 picking?'<button class="secondary" id="pickAll">'+(picking.size===any?'Desmarcar todos':'Selecionar todos')+'</button><button class="primary" id="pickDrop" data-i="Trash2"'+(picking.size?'':' disabled')+'>Apagar'+(picking.size?' '+picking.size:'')+'</button><button class="secondary" id="pickEnd">Cancelar</button>':
 (lib.length>5?'<input type="search" id="find" placeholder="Nome, jogador, evento ou data" aria-label="Procurar nos estudos">':'')+'<button class="primary" id="more" data-i="Upload">Importar</button><button class="secondary" id="backup" data-i="Download">Cópia de segurança</button>'+(any?'<button class="secondary" id="pickStart">Selecionar</button>':'')+(lib.length>5?'':'<button class="secondary" id="demo">Exemplo</button>'))
 if(trashed&&!picking)$('undoDrop').onclick=undoDrop
 const marks=[...lib.map((s,i)=>['open'+i,'del'+i,'open'+studyId(s,true),s]),...recent.map((s,i)=>['recent'+i,'gone'+i,'recent'+studyId(s,false),s])]
 if(picking){
  $('pickAll').onclick=()=>{picking=picking.size===any?new Set():new Set(marks.map(m=>m[2]));library()}
  $('pickEnd').onclick=()=>{picking=null;library()}
  $('pickDrop').onclick=()=>dropStudies(picking)
 }else{
  $('more').onclick=()=>$('import').click();if(lib.length<6)$('demo').onclick=demo;$('backup').onclick=backup;$('backup').disabled=!any
  if(any)$('pickStart').onclick=()=>{picking=new Set();library()}
  if(lib.length>5){
   const sift=()=>{const q=$('find').value.toLowerCase().trim();for(const a of $('pageBody').querySelectorAll('article'))a.hidden=!a.dataset.name.includes(q)}
   $('find').value=query;$('find').oninput=sift;if(query)sift()
  }
 }
 for(const [open,del,mark,s] of marks){
  $(open).onclick=()=>{
   if(!picking)return replace(s)
   picking.has(mark)?picking.delete(mark):picking.add(mark)
   library();$(open).focus?.()
  }
  if(!picking)$(del).onclick=()=>dropStudies(new Set([mark]))
 }
}
$('library').onclick=library
function saveFile(name,text,type){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
function backup(){
 const data={app:'gambito',version:1,date:new Date().toISOString(),lib:get('lib',[]),recent:get('recent',[]),solved:get('solved',[]),cfg}
 saveFile('seadevil-'+data.date.slice(0,10)+'.json',JSON.stringify(data),'application/json')
 say('Cópia de segurança baixada.')
}
// Cada estudo é refeito lance a lance. Um arquivo estragado não altera o que já existe.
function checkStudy(s){
 if(typeof s?.base!=='string'||!s.root||!Array.isArray(s.choices))throw Error('Cópia de segurança inválida.')
 let total=0
 const clean=(n,fen,depth)=>{
  if(++total>4000||depth>800||!Array.isArray(n.kids))throw Error('Cópia de segurança inválida.')
  for(const k of n.kids){
   const b=new Chess(fen),m=/^([a-h][1-8][a-h][1-8][qrbn]?|[PNBRQ]@[a-h][1-8])$/.test(k.m)&&b.move(obj(k.m))
   if(!m)throw Error('Cópia de segurança com lance inválido.')
   k.san=m.san;clean(k,b.fen(),depth+1)
   if(k.ev!=null&&!Number.isFinite(k.ev))k.ev=null
   if(k.by!=null&&typeof k.by!=='string')delete k.by
   if(k.best&&!(Array.isArray(k.best)&&k.best.every(u=>/^([a-h][1-8][a-h][1-8][qrbn]?|[PNBRQ]@[a-h][1-8])$/.test(u))))delete k.best
   for(const f of ['note','clk'])if(k[f]!=null&&typeof k[f]!=='string')delete k[f]
   if(k.before&&!(Array.isArray(k.before)&&k.before.every(x=>typeof x==='string')))delete k.before
   if(k.nags&&!(Array.isArray(k.nags)&&k.nags.every(Number.isInteger)))delete k.nags
   for(const key of Object.keys(k.drawings||{}))if(!/^([a-h][1-8]){2}$/.test(key)||!paint[k.drawings[key]])delete k.drawings[key]
  }
 }
 const base=checkFen(s.base);clean(s.root,base,0)
 let n=s.root
 for(const i of s.choices)if(!(n=n.kids[i]))throw Error('Cópia de segurança inválida.')
 return {base,root:s.root,choices:s.choices,at:Math.max(0,Math.min(s.at|0,s.choices.length)),flip:!!s.flip,mode:'analysis',power:true,human:'w',level:2,
  gameName:String(s.gameName||'Estudo').slice(0,90),currentId:String(s.currentId||'').replace(/\D/g,''),date:String(s.date||'').slice(0,20)}
}
function restoreBackup(text){
 let data;try{data=JSON.parse(text)}catch{throw Error('O arquivo está com defeito. Nada foi alterado.')}
 const {lib,recent=[],solved=[]}=data||{}
 if(data?.app!=='gambito'||![lib,recent,solved].every(Array.isArray))throw Error('Este arquivo não é uma cópia do Seadevil.')
 if((data.version??1)!==1)throw Error(data.version>1?'Esta cópia é de uma versão mais nova do Seadevil. Atualize o programa e tente de novo.':'Cópia de segurança inválida.')
 // Tudo é conferido antes da primeira gravação.
 const books=lib.map(checkStudy),others=recent.map(checkStudy)
 const mine=get('lib',[]),known=new Set(mine.map(studyKey)),ids=new Set(mine.map(s=>s.currentId))
 // Restaure também os recentes como estudos salvos, sem expulsar os oito recentes deste navegador.
 // O mesmo conteúdo com nomes diferentes foi guardado de propósito. Com o mesmo nome, é repetição.
 const seen=new Set(),added=books.filter(s=>{const k=studyKey(s),twin=s.gameName+'|'+k;if(known.has(k)||seen.has(twin))return false;seen.add(twin);return true})
 for(const s of added)known.add(studyKey(s))
 for(const s of others){
  const key=studyKey(s)
  if(!known.has(key)){known.add(key);added.push(s)}
 }
 let id=Date.now()
 for(const s of added){
  while(!s.currentId||ids.has(s.currentId))s.currentId=String(id++)
  ids.add(s.currentId)
 }
 if(!put('lib',[...mine,...added]))throw Error('Não coube no armazenamento do navegador.')
 put('solved',[...new Set([...get('solved',[]),...solved.filter(x=>typeof x==='string'||typeof x==='number').map(String)])])
 return added.length
}
// Um arquivo pode trazer muitas partidas. Cada uma só é lida quando aberta.
function splitGames(text){
 return text.replace(/\r\n?/g,'\n').trim().split(/\n(?=\[Event\s+")/).map(s=>s.trim()).filter(Boolean)
}
function gameTags(s){const t={};for(const m of s.slice(0,3000).matchAll(/^\[(\w+)\s+"([^"]*)"\]/gm))t[m[1]]=m[2];return t}
function openText(text){
 text=text.replace(/^\uFEFF/,'').trim()
 if(text[0]==='{'&&/"app"\s*:\s*"gambito"/.test(text)){
  const n=restoreBackup(text);library();say(n?n+(n>1?' estudos restaurados.':' estudo restaurado.'):'Todos os estudos da cópia já estavam aqui.');return
 }
 const games=splitGames(text)
 if(games.length<2){readGame(text);closeModal();return}
 chooseGame(games)
}
function chooseGame(games){
 const list=games.map(s=>{const t=gameTags(s);return {s,name:(t.White||'?')+' × '+(t.Black||'?'),info:[t.Event,(t.Date||'').replace(/\.\?\?/g,'').split('.').reverse().join('/'),t.ECO,t.Result].filter(x=>x&&!/^\?+$/.test(x)).join(' · ')}})
 modal(games.length.toLocaleString('pt-BR')+' partidas no arquivo','<input type="search" id="find" placeholder="Procurar jogador, evento, data ou abertura" aria-label="Procurar partida"><div id="found" class="games"></div><small id="foundCount"></small><div class="bad" id="err"></div>')
 const show=()=>{
  const q=$('find').value.toLowerCase().trim().split(/\s+/),hits=list.filter(x=>{const t=(x.name+' '+x.info).toLowerCase();return q.every(w=>t.includes(w))})
  $('found').innerHTML=hits.slice(0,100).map(x=>'<button data-game="'+list.indexOf(x)+'"><b>'+esc(x.name)+'</b><small>'+esc(x.info)+'</small></button>').join('')
  $('foundCount').textContent=hits.length>100?'Mostrando 100 de '+hits.length.toLocaleString('pt-BR')+'. Refine a busca para ver as outras.':hits.length?'Clique numa partida para abrir.':'Nenhuma partida encontrada.'
 }
 $('found').onclick=e=>{const b=e.target.closest('[data-game]');if(b)try{readGame(list[+b.dataset.game].s);closeModal();go(0)}catch(x){$('err').textContent=x.message}}
 $('find').oninput=show;show();$('find').focus?.()
}
$('import').onclick=()=>{
 modal('Importar','<label>Arquivo PGN, FEN ou cópia de segurança<input type="file" id="file" accept=".pgn,.fen,.txt,.json"></label><label>Ou cole uma partida ou posição<textarea id="raw" placeholder="1. e4 e5 2. Nf3 Nc6"></textarea></label><small>Também dá para soltar o arquivo sobre a janela ou colar com Ctrl+V direto no tabuleiro. O estudo atual fica em Recentes.</small><div class="bad" id="err"></div><button id="load" class="primary">Abrir no tabuleiro</button><button id="toEditor" class="secondary">Montar com as peças</button>')
 $('toEditor').onclick=()=>{closeModal();openEditor()}
 const open=text=>{try{openText(text)}catch(e){$('err').textContent=e instanceof SyntaxError?'Arquivo ilegível.':e.message}}
 $('file').onchange=async()=>{const f=$('file').files[0];if(f)open(await f.text())}
 $('load').onclick=()=>open($('raw').value)
}
function dropped(text){
 if(trial)return say('Encerre o treino antes de abrir outra partida.')
 try{openText(text)}catch(e){$('import').onclick();$('raw').value=text.slice(0,300000);$('err').textContent=e instanceof SyntaxError?'Arquivo ilegível.':e.message}
}
document.addEventListener('paste',e=>{
 if($('modal').open||/^(INPUT|TEXTAREA)$/.test(e.target?.tagName))return
 const text=e.clipboardData?.getData('text')?.trim()
 if(text){e.preventDefault();dropped(text)}
})
document.addEventListener('dragover',e=>e.preventDefault())
document.addEventListener('drop',async e=>{
 e.preventDefault()
 const f=e.dataTransfer?.files?.[0]
 if(f)dropped(await f.text())
})
