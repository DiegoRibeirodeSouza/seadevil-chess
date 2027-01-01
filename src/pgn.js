// A PGN is parsed off the active board. Commit only after validating every move.
function readComment(n,s){
 const body=s.replace(/\[%(cal|csl)\s+([^\]]*)\]/gi,(all,type,list)=>{
  let arrows=type.toLowerCase()==='cal',entries=list.split(',').map(t=>t.trim())
  if(!entries.every(t=>(arrows?/^[RGBY][a-h][1-8][a-h][1-8]$/:/^[RGBY][a-h][1-8]$/).test(t)))return all
  n.drawings??={}
  for(let t of entries)n.drawings[arrows?t.slice(1):t.slice(1).repeat(2)]=t[0]
  return ''
 }).replace(/\[%(clk|eval)\s+([^\]]*)\]/gi,(all,type,value)=>{
  value=value.trim()
  if(type.toLowerCase()==='clk'){if(!/^\d+:\d\d:\d\d(\.\d+)?$/.test(value)||n.clk)return all;n.clk=value;return ''}
  const m=value.match(/^(?:#(-?\d+)|(-?\d+(?:\.\d+)?))(?:,\d+)?$/)
  if(!m||n.evalTag)return all
  n.evalTag=value;n.ev=m[1]?(m[1][0]==='-'?-1:1)*(30000-2*Math.abs(m[1])):Math.round(m[2]*100)
  return ''
 }).trim()
 if(body)n.note=[n.note,body].filter(Boolean).join('\n')
}
function parseStudy(source){
 if(!source||source.length>300000)throw Error('Informe uma partida de até 300 mil caracteres.')
 const tags=Object.create(null)
 let s=source.trim().replace(/\r\n?/g,'\n')
 while(s.startsWith('[')){
  let tag=s.match(/^\[\s*([A-Za-z0-9_]+)\s+"((?:\\.|[^"\\])*)"\s*\]/)
  if(!tag)throw Error('Cabeçalho PGN inválido.')
  tags[tag[1]]=tag[2].replace(/\\(["\\])/g,'$1')
  s=s.slice(tag[0].length).trimStart()
 }
 const crazy=/^(crazy|zh$)/i.test(tags.Variant||''),fen=tags.FEN?checkFen(casaFen(tags.FEN,crazy)):crazy?casaStart:start,root=node()
 const rx=/\s+|\{[^}]*\}|;[^\n]*|[()]|\$\d+|\d+\.+|\.{3}|[^\s{}();$]+/gy
 const parts=[]
 while(rx.lastIndex<s.length){
  const tok=rx.exec(s)
  if(!tok)throw Error('Comentário ou símbolo PGN incompleto.')
  if(!/^\s|^\d+\.+$|^\.{3}$/.test(tok[0]))parts.push(tok[0])
 }
 let i=0,total=0,outcome=''
 function branch(parent,initial,depth){
  if(depth>40)throw Error('Muitas variantes aninhadas.')
  const b=new Chess(initial)
  let n=parent,previous=null,before='',plies=0,prefix=[]
  while(i<parts.length){
   let t=parts[i++]
   if(t===')'){
    if(!previous||!depth)throw Error('Parêntese inesperado ou variante vazia.')
    return
   }
   if(t[0]==='{'||t[0]===';'){
    const comment=t[0]===';'?t.slice(1):t.slice(1,-1)
    if(depth&&!previous)prefix.push(comment)
    else readComment(n,comment)
    continue
   }
   if(outcome)throw Error('Abra uma partida por vez.')
   if(t==='('){
    if(!previous)throw Error('Variante sem lance de referência.')
    branch(previous,before,depth+1)
    continue
   }
   if(['1-0','0-1','1/2-1/2','*'].includes(t)){
    if(depth)throw Error('Resultado dentro de uma variante.')
    outcome=t;continue
   }
   if(t.startsWith('$')||marks.includes(t)){
    if(!previous)throw Error('Símbolo sem lance de referência.')
    const code=t[0]==='$'?Number(t.slice(1)):marks.indexOf(t)
    if(code>255)throw Error('Símbolo NAG inválido.')
    ;(n.nags??=[]).push(code);continue
   }
   const suffix=t.match(/[!?]+$/)?.[0]
   if(suffix&&!marks.includes(suffix))throw Error('Símbolo de lance inválido.')
   t=t.replace(/[!?]+$/,'').replace(/^0-0-0/,'O-O-O').replace(/^0-0/,'O-O')
   if(!/^(?:O-O(?:-O)?|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=?[QRBN])?|[PNBRQ]?@[a-h][1-8])[+#]?$/.test(t))throw Error('Notação inválida em '+t.slice(0,20))
   if(++total>4000||++plies>800)throw Error('Estudo grande demais para esta versão.')
   before=b.fen()
   const m=b.move(t)
   if(!m)throw Error('Lance ilegal em '+t+'. Confira também as variantes.')
   const child=node(m)
   if(prefix.length)child.before=prefix
   if(suffix)child.nags=[marks.indexOf(suffix)]
   n.kids.push(child);previous=n;n=child;prefix=[]
  }
  if(depth)throw Error('Variante sem parêntese de fechamento.')
 }
 branch(root,fen,0)
 if(!root.kids.length&&!tags.FEN&&!tags.Event&&!root.note&&!root.drawings)throw Error('Nenhum lance encontrado.')
 if(outcome)tags.Result=outcome
 if(tags.Result&&!['1-0','0-1','1/2-1/2','*'].includes(tags.Result))throw Error('Resultado inválido.')
 root.headers=tags
 const choices=[]
 let n=root
 while(n.kids.length){choices.push(0);n=n.kids[0]}
 return {root,choices,base:fen,at:choices.length,level,mode:'analysis',flip:false,power:true,human:'w',currentId:'',gameName:tags.Event||'Partida importada'}
}
function readGame(text){
 const s=text.replace(/^\uFEFF/,'').trim()
 if(/^[prnbqk1-8~]+\//i.test(s))return setup(checkFen(casaFen(s.replace(/\s+/g,' '))))
 replace(parseStudy(s));recallReview()
}
function commentText(n){
 const groups={cal:[],csl:[]}
 for(const [m,c] of Object.entries(n.drawings||{})){
  const a=m.slice(0,2),b=m.slice(2)
  if(a===b)groups.csl.push(c+a)
  else groups.cal.push(c+m)
 }
 const parts=[n.note]
 if(n.evalTag)parts.push('[%eval '+n.evalTag+']')
 if(n.clk)parts.push('[%clk '+n.clk+']')
 else if(n.remainingMs!=null&&!/\[%clk\s/i.test(n.note||''))parts.push('[%clk '+clockStamp(n.remainingMs)+']')
 for(const [code,values] of Object.entries(groups))if(values.length)parts.push('[%'+code+' '+values.join(',')+']')
 const s=parts.filter(Boolean).join(' ')
 return s?'{'+s.replace(/[{}]/g,'')+'}':''
}
function pgn(){
 const root=path[0],b=new Chess(base),tags={...root.headers}
 if(!tags.Event)tags.Event=gameName||'Seadevil Chess'
 if(isCasa(base))tags.Variant='Crazyhouse'
 if(!blank()){tags.SetUp='1';tags.FEN=base}
 let n=root
 while(n.kids.length){n=n.kids[0];b.move(obj(n.m))}
 if(n.timeResult)tags.Termination=n.agreed==='resign'||n.agreed==='draw'?'normal':n.agreed?'adjudication':'time forfeit'
 tags.Result=n.timeResult?n.timeResult:b.in_checkmate()?(b.turn()==='w'?'0-1':'1-0'):b.in_draw()?'1/2-1/2':tags.Result||'*'
 const headers=Object.entries(tags).map(([k,v])=>'['+k+' "'+String(v).replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/[\n\r]/g,' ')+'"]').join('\n')
 function output(parent,ply,idx){
  const parts=[]
  let first=true
  while(parent.kids.length){
   const n=parent.kids[idx]
   if(n.before)for(const s of n.before)parts.push('{'+s.replace(/[{}]/g,'')+'}')
   const label=plyLabel(ply)
   if(first||!label.endsWith('...')||parent.kids.length>1||parent.note||parent.drawings)parts.push(label)
   parts.push(n.san)
   if(n.nags)for(const code of n.nags)parts.push('$'+code)
   const comment=commentText(n)
   if(comment)parts.push(comment)
   if(!idx)for(let i=1;i<parent.kids.length;i++)parts.push('('+output(parent,ply,i)+')')
   first=parent.kids.length>1;parent=n;ply++;idx=0
  }
  return parts.join(' ')
 }
 return headers+'\n\n'+[commentText(root),output(root,1,0),tags.Result].filter(Boolean).join(' ')
}
