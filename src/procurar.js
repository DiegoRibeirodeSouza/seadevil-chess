// Procurar tudo num lugar só: comandos dos menus, estudos, partidas e aberturas. Ctrl+K.
const plain=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
let finds=[],findAt=0,findToken=0
function findCommands(){
 const out=[]
 for(const [menu,items] of menuTree())for(const m of items)if(m&&!m.off)out.push({t:m.t.replace(/…$/,''),s:menu,k:m.k,on:m.on,run:m.run,i:({'Arquivo':'FileText','Editar':'Undo2','Jogar':'Swords','Análise':'Activity','Treinar':'Target','Configurações':'Settings2','Ajuda':'CircleHelp'})[menu]})
 out.push({t:'Início',s:'Página',i:'House',run:()=>openStart()},{t:'Seu jogo',s:'Página',i:'ChartNoAxesCombined',run:()=>openMine()},{t:'Estatísticas',s:'Página',i:'ChartPie',run:()=>openStats()},{t:'Diário',s:'Página',i:'NotebookPen',run:()=>openDiary()},{t:'Tabuleiro de análise',s:'Página',i:'ChartNoAxesCombined',run:()=>$('analysis').click()},{t:'Todos os treinos',s:'Página',i:'Target',run:leaveTrial(()=>train())})
 return out
}
// Cada palavra digitada precisa aparecer. O começo do nome vale mais que o meio.
function rankFind(text,q){
 const s=plain(text),words=plain(q).split(/\s+/).filter(Boolean)
 let score=0
 for(const w of words){const i=s.indexOf(w);if(i<0)return -1;score+=i===0?4:/[^a-z0-9]/.test(s[i-1])?3:1}
 return score-s.length/200
}
function gather(q){
 const pickTop=(list,n,text)=>list.map(x=>[rankFind(text(x),q),x]).filter(([r])=>r>=0).sort((a,b)=>b[0]-a[0]).slice(0,n).map(([,x])=>x)
 const saved=get('lib',[]).map(s=>[s,'Estudo']),recent=get('recent',[]).map(s=>[s,'Recente'])
 if(!q.trim()){
  const all=findCommands(),want=['Início','Nova partida','Tática','Corrida de táticas','Minhas partidas e bases','Tabuleiro e peças','Preferências']
  return [...recent.slice(0,3).map(studyFind),...want.map(t=>all.find(x=>x.t===t)).filter(Boolean)]
 }
 const names=typeof openingData.names==='string'?openingData.names.split('|'):openingData.names,b=dados&&myBase()
 return [...pickTop(findCommands(),7,x=>x.t+' '+x.s),...pickTop([...saved,...recent],5,([s])=>s.gameName+' '+Object.values(s.root.headers||{}).join(' ')).map(studyFind),
  ...(b&&q.trim().length>2?pickTop([...new Set(names.map(n=>n.slice(3)))],4,n=>n).map(n=>({t:n,s:'Suas partidas com esta abertura',i:'BookOpen',run:leaveTrial(()=>searchBase(myBase(),false,{filters:[],opening:n}))})):[])]
}
const studyFind=([s,kind])=>({t:s.gameName||'Sem nome',s:kind||'Recente',i:'Library',run:leaveTrial(()=>replace(s))})
function drawFinds(){
 const box=$('findList')
 box.innerHTML=finds.length?finds.map((f,i)=>'<div role="option" id="find'+i+'" aria-selected="'+(i===findAt)+'" data-find="'+i+'">'+icon(f.i||'Search')+'<span>'+esc(f.t)+'</span><small>'+esc(f.s)+(f.on==null?'':f.on?' · ligado':' · desligado')+'</small>'+(f.k?'<kbd>'+f.k+'</kbd>':'')+'</div>').join(''):'<p>Nada com esse nome.</p>'
 $('findText').setAttribute('aria-activedescendant',finds.length?'find'+findAt:'')
 $('find'+findAt)?.scrollIntoView?.({block:'nearest'})
}
async function lookUp(){
 const q=$('findText').value,token=++findToken
 finds=gather(q);findAt=0;drawFinds()
 // As partidas vêm do disco: chegam um instante depois, no fim da lista.
 const b=dados&&q.trim().length>2&&myBase()
 if(!b)return
 await new Promise(ok=>setTimeout(ok,180));if(token!==findToken)return
 const r=await ask('procurar',{base:b.id,busca:q.trim()}).catch(()=>null)
 if(!r?.partidas?.length||token!==findToken||!$('finder').open)return
 finds.push(...r.partidas.slice(0,5).map(p=>({t:p.brancas+' × '+p.pretas,s:[p.res,dayOf(p.data)].filter(Boolean).join(' · '),i:'Database',run:leaveTrial(()=>openGame({base:b.id,id:p.id}).catch(e=>say(e.message)))})))
 drawFinds()
}
function openFinder(){
 if(locked||liveOn())return say(lockText)
 closeMenu();if($('modal').open)closeModal()
 if(dados&&!baseList.length)loadBases().catch(()=>{})
 $('findText').value='';$('finder').showModal();lookUp();$('findText').focus()
}
function takeFind(i){const f=finds[i];if(!f)return;$('finder').close();f.run()}
$('findText').oninput=lookUp
$('findText').onkeydown=e=>{
 e.stopPropagation()
 const n=finds.length
 if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(n){findAt=(findAt+(e.key==='ArrowDown'?1:n-1))%n;drawFinds()}}
 else if(e.key==='Enter'){e.preventDefault();takeFind(findAt)}
}
$('findList').onclick=e=>{const o=e.target.closest('[data-find]');if(o)takeFind(+o.dataset.find)}
$('finder').onclick=e=>{if(e.target===$('finder'))$('finder').close()}
$('findOpen').onclick=openFinder
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&e.key.toLowerCase()==='k'){e.preventDefault();$('finder').open?$('finder').close():openFinder()}})
// --- Imprimir ou salvar em PDF: a partida com comentários, notas e diagramas ---
function printGame(){
 if(path.length<2)return say('Não há lances para imprimir.')
 const tags=path[0].headers||{},who=c=>{const s=tags[c==='w'?'White':'Black'],e=tags[c==='w'?'WhiteElo':'BlackElo'];return s&&s!=='?'?s+(/^\d+$/.test(e||'')?' ('+e+')':''):cn(c)}
 const r=power?report():null,book=bookPly(),t=trail(),spots=[]
 // Um diagrama nos erros graves, nos lances brilhantes, nos comentados e no fim. No máximo oito.
 for(let i=1;i<path.length;i++){const k=r?grade(i,book):'';if(path[i].note||k==='bad'||k==='bril')spots.push(i)}
 const shown=(spots.length>7?spots.filter((_,k)=>k%Math.ceil(spots.length/7)===0):spots).concat(spots.at(-1)===path.length-1?[]:[path.length-1])
 const here=at;at=path.length-1;const [,eco,name]=opening();at=here
 let sheet=$('sheet');sheet?.remove()
 sheet=document.createElement('article');sheet.id='sheet'
 sheet.innerHTML='<header><h1>'+esc(who('w'))+' × '+esc(who('b'))+'</h1><p>'+esc([tags.Event,tags.Date?.replace(/\.\?\?/g,'').split('.').reverse().join('/'),[eco,name].join(' ').trim(),tags.Result!=='*'&&tags.Result].filter(s=>s&&s!=='?'&&s!=='????').join(' · '))+'</p>'+
  (r?'<p>Precisão: brancas '+(r.w?.accuracy??'—')+'%, pretas '+(r.b?.accuracy??'—')+'%.</p>':'')+'</header><div class="sheetMoves">'+notation().replace(/ data-n="\d+"/g,'').replace(/<button/g,'<span class="mv"').replace(/<\/button>/g,'</span>')+'</div><div class="sheetBoards">'+
  shown.map(i=>'<figure><div class="mini">'+miniBoard(new Chess(t[i].fen),path[i].m,flip)+'</div><figcaption>'+plyLabel(i)+' '+local(path[i].san)+(r&&grade(i,book)&&['bad','bril'].includes(grade(i,book))?' · '+grades[grade(i,book)]:'')+(['bad'].includes(r?grade(i,book):'')&&path[i-1].best?.length?'. Melhor: '+bestSan(i,3):'')+'</figcaption></figure>').join('')+'</div><footer>Seadevil Chess</footer>'
 document.body.append(sheet)
 // A notação da tela é refeita no próximo desenho.
 movesHTML='';seenTree=[];historyUI()
 globalThis.addEventListener('afterprint',()=>sheet.remove(),{once:true})
 print()
}
