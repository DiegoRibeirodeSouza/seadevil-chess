// Original artwork. Geometry is shared by both sides of each set.
// Each renderer returns a complete inline SVG, including in detached drag previews.
// A ordem é guardada nas preferências de cada pessoa: conjunto novo entra sempre no fim.
const pieceSets=['Seadevil','Imperial','Bauhaus','Gravura','Medalhão','Pixel','Cburnett','Corcel',...drawnSets.map(s=>s[0])]
const svgPiece=body=>'<svg viewBox="0 0 64 64" aria-hidden="true">'+body+'</svg>'
const shapePath=(d,attr='')=>'<path d="'+d+'" '+attr+'/>'
const disk=(x,y,r,attr='')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" '+attr+'/>'
function imperialPiece(t,dark){
 const edge=dark?'#171118':'#53351c',gold=dark?'#efbf68':'#ae722c'
 const body=dark?'url(#ebony)':'url(#ivory)'
 const curve=d=>shapePath(d,'fill="none" stroke="'+gold+'" stroke-width="1.85"')
 const metal=d=>shapePath(d,'fill="url(#brass)" stroke-width="1.25"')
 const base=shapePath('M18 43Q15 44 15 48Q9 51 10 57Q32 61 54 57Q55 51 49 48Q49 44 46 43Z')+
 metal('M15 47Q32 44 49 47L50 50Q32 47 14 50Z')+curve('M13 55Q32 52 51 55')
 const stem=shapePath('M23 23Q27 34 17 44Q32 41 47 44Q37 34 41 23Z')+curve('M28 31Q28 35 24 40')+
 metal('M20 25Q32 23 44 25L43 29Q32 27 21 29Z')
 const crowns={
  p:disk(32,20,10)+curve('M26 19Q26 15 31 14'),
  r:shapePath('M13 8H21V14H27V8H37V14H43V8H51L49 22L42 26H22L15 22Z')+
     curve('M16 20H48M23 17V20M37 17V20'),
  b:shapePath('M23 26Q11 19 32 6Q53 19 41 26Z')+curve('M37 12L29 22')+disk(32,6,3.2,'fill="url(#brass)"'),
  q:shapePath('M20 26L10 11L23 19L21 6L29 17L32 5L35 17L43 6L41 19L54 11L44 26Z')+
     [[10,11],[21,7],[32,5],[43,7],[54,11]].map(([x,y])=>disk(x,y,2.55,'fill="url(#brass)" stroke-width="1.35"')).join('')+curve('M19 23Q32 19 45 23'),
  k:metal('M30 3H34V7H39V11H34V17H30V11H25V7H30Z')+
     shapePath('M21 26C8 11 20 10 27 16Q32 10 37 16C44 10 56 11 43 26Z')+curve('M32 16V22M22 17L26 22M42 17L38 22')
 }
 const knight=shapePath('M16 44Q16 37 26 32Q33 28 32 22L22 28Q16 36 10 32L7 28L14 21L19 12L18 5L26 9L32 5L32 10C48 11 55 26 49 45Q32 41 16 44Z')+
 curve('M34 13Q49 17 46 39M13 24L20 30M18 15L30 24M12 29L13 28M39 18L43 16M43 23L48 21M45 29L50 28M46 35L50 35')+
 disk(22,18,1.65,'stroke="none" fill="'+(dark?gold:edge)+'"')
 return svgPiece('<g fill="'+body+'" stroke="'+edge+'" stroke-width="2.15" stroke-linejoin="round" stroke-linecap="round">'+
  (t==='n'?knight:stem+crowns[t]+metal('M20 25Q32 23 44 25L43 29Q32 27 21 29Z'))+base+'</g>')
}
function bauhausPiece(t,dark){
 const edge='#111c2d',body=dark?edge:'#fffcf2',cut=dark?'#d6e1f1':edge
 const etch=d=>shapePath(d,'stroke="'+cut+'" stroke-width="3" fill="none"')
 const forms={
  p:disk(32,21,10)+shapePath('M27 31H37L44 48H20Z'),
  n:shapePath('M14 48L33 27L17 35L7 28L23 8H34Q50 8 50 29V48Z')+disk(23,21,2.4,'fill="'+cut+'" stroke="none"')+etch('M33 14L43 24V42'),
  r:shapePath('M13 9H21V17H28V9H36V17H43V9H51V24L45 30V48H19V30L13 24Z')+etch('M17 24H47'),
  b:shapePath('M32 6L47 24L38 33L46 48H18L26 33L17 24Z')+etch('M39 16L28 27M25 33H39'),
  q:shapePath('M8 15L23 28L32 10L41 28L56 15L46 48H18Z')+etch('M19 39H45')+[[8,10],[32,5],[56,10]].map(([x,y])=>disk(x,y,3)).join(''),
  k:shapePath('M29 4H35V10H41V16H35V22H50L43 48H21L14 22H29V16H23V10H29Z')+etch('M21 30H43')
 }
 return svgPiece('<g stroke="'+edge+'" stroke-width="2.8" stroke-linejoin="round" fill="'+body+'">'+forms[t]+
 shapePath('M14 52H50V58H14Z')+'</g>')
}
function engravingPiece(t,dark){
 const ink='#241e21',body=dark?'#2e2428':'#fffaf0',line=dark?'#f8ead0':ink
 const stroke=d=>shapePath(d,'stroke="'+line+'" stroke-width="1.75" fill="none"')
 const base=shapePath('M20 45C17 47 17 50 12 52L10 57H54L52 52C47 50 47 47 44 45Z')+stroke('M14 52H50M19 48H45')
 const forms={
  p:shapePath('M20 46Q27 39 26 30L22 29Q20 27 24 25L27 25A9 9 0 1 1 37 25H40Q44 27 42 29L38 30Q37 39 44 46Z')+stroke('M24 27H40M30 32Q30 38 27 42M27 20Q26 16 31 14'),
  n:shapePath('M14 46Q15 40 24 35Q30 32 33 24L26 28L19 29L14 34L9 33L7 27L17 15L20 11L18 4L26 9C32 8 40 9 45 14L41 15L50 21L46 23L53 30L49 31L53 39L49 41L50 46Z')+
    stroke('M29 12C39 12 47 28 43 43M27 15L30 22L35 20M13 21L20 28M11 29L14 27M20 41Q36 36 36 25M32 39L38 34M35 42L39 39')+disk(21,17,1.8,'stroke="none" fill="'+line+'"'),
  r:shapePath('M14 9H21V16H28V9H36V16H43V9H50V23L43 28L44 42L48 46H16L20 42L21 28L14 23Z')+stroke('M16 22H48M21 27H43M21 41H43M24 30V38M37 30V38M40 30V38'),
  b:shapePath('M15 46Q28 38 24 32Q8 24 32 8Q56 24 40 32Q36 38 49 46Z')+disk(32,7,3.1)+stroke('M37 15L28 26M39 18L33 25M22 31Q32 27 42 31M26 35H38M28 38L25 42M35 37L39 43'),
  q:shapePath('M16 46Q24 41 19 35L9 15L22 27L20 9L29 24L32 6L35 24L44 9L42 27L55 15L45 35Q40 41 48 46Z')+[[9,15],[20,9],[32,6],[44,9],[55,15]].map(([x,y])=>disk(x,y,3.3)).join('')+stroke('M19 33Q32 25 45 33M21 37Q32 30 43 37M22 41Q32 35 42 41')+disk(32,35,2.5,'fill="'+line+'" stroke="none"'),
  k:shapePath('M32 4V17M26 9H38','stroke-width="4"')+shapePath('M16 46Q23 41 19 35C0 14 17 13 26 22Q32 8 38 22C47 13 64 14 45 35Q41 41 48 46Z')+
    stroke('M26 22Q32 30 32 34Q32 30 38 22M20 35Q32 30 44 35M21 39Q32 34 43 39M14 22Q12 25 18 30M49 22Q51 25 46 30')
 }
 return svgPiece('<g stroke="'+ink+'" stroke-width="2.15" stroke-linejoin="round" stroke-linecap="round" fill="'+body+'">'+forms[t]+base+'</g>')
}
function medalPiece(t,dark){
 const face=dark?'#222938':'#fff8e5',ink=dark?'#fff3d6':'#292632',edge=dark?'#10121f':'#473323'
 const forms={
  p:disk(32,25,6.7)+shapePath('M29 29H35L40 40H24Z'),
  r:shapePath('M20 19H25V24H29V19H35V24H39V19H44V28L40 31V40H24V31L20 28Z')+shapePath('M24 28H40','stroke="'+face+'" stroke-width="2"'),
  n:shapePath('M22 40L32 28L22 33L17 28L26 18L25 14L31 17Q45 17 44 40Z')+disk(27,23,1.8,'fill="'+face+'"'),
  b:shapePath('M32 14L42 27L35 33L41 40H23L29 33L22 27Z')+shapePath('M37 20L30 28','stroke="'+face+'" stroke-width="2.5"'),
  q:shapePath('M17 23L27 31L32 19L37 31L47 23L41 40H23Z')+disk(17,20,2.5)+disk(32,16,2.5)+disk(47,20,2.5),
  k:shapePath('M30 14H34V18H39V22H34V26H44L39 40H25L20 26H30V22H25V18H30Z')
 }
 return svgPiece(disk(32,33,28,'fill="'+edge+'"')+disk(32,31,27.5,'fill="'+face+'" stroke="'+edge+'" stroke-width="2.3"')+disk(32,31,23.6,'stroke="'+(dark?'#efc371':'#ab782d')+'" stroke-width="1.7" fill="none"')+'<g fill="'+ink+'">'+forms[t]+shapePath('M22 42H42V45H22Z')+'</g>')
}

const pixelRows={
 p:['','','','6:4','5:6','5:6/6','5:6','6:4','5:6','6:4','5:6','4:8','3:10','3:10'],
 r:['','','3:2,7:2,11:2','3:2,7:2,11:2','3:10','3:10','4:8','5:6','5:6','5:6','5:6','4:8','3:10','2:12'],
 n:['','5:1','5:5','4:7','3:9/5','3:9/5','2:11','1:4,6:7','2:2,7:6','6:7','4:9','4:9','3:10','2:12'],
 b:['','7:2','7:2','6:4','5:6/9','4:8/8','4:8/7','5:6','6:4','5:6','6:4','5:6','3:10','2:12'],
 q:['','7:2','2:2,7:2,12:2','2:2,7:2,12:2','7:2','2:2,6:4,12:2','2:3,6:4,11:3','3:10','3:10','4:8','5:6','5:6','4:8','2:12'],
 k:['','7:2','5:6','7:2','7:2','3:4,9:4','2:12','2:12','3:10','4:8','5:6','5:6','4:8','2:12']
}
function pixelPiece(t,dark){
 const grid=pixelRows[t].map(line=>{
  const [parts,hole]=line.split('/'),cells=new Set()
  if(parts)for(const part of parts.split(',')){
   let [x,w]=part.split(':').map(Number)
   for(let i=0;i<w;i++)cells.add(x+i)
  }
  cells.delete(Number(hole));return cells
 })
 const layers=['','','','']
 for(let y=0;y<16;y++)for(let x=0;x<16;x++){
  const here=grid[y]?.has(x),l=grid[y]?.has(x-1),r=grid[y]?.has(x+1),u=grid[y-1]?.has(x),d=grid[y+1]?.has(x)
  if(!here&&!l&&!r&&!u&&!d)continue
  const layer=!here?0:!r||y===13||y===11?1:!l||!u?3:2
  layers[layer]+='M'+(4*x)+' '+(4*y)+'h4v4h-4Z'
 }
 const tones=dark?['#111523','#24283b','#414c68','#8792b1']:['#1e2031','#c9c0a6','#fff1d2','#ffffff']
 return svgPiece('<g shape-rendering="crispEdges">'+layers.map((d,i)=>shapePath(d,'fill="'+tones[i]+'"')).join('')+'</g>')
}
// Conjunto clássico de Colin M.L. Burnett. Créditos em vendor/CBURNETT.txt.
const cburnettPiece=(t,dark)=>svgPiece('<g transform="scale(1.42222)">'+cburnett[(dark?'b':'w')+t]+'</g>')
const pieceCache=new Map()
// Peões menores que os outros e no meio da casa: escala, meio do peão e meio do bispo no desenho original, medidos de 0 a 1.
// Os nossos ficam com 70% da altura do bispo; os de outros autores, com até 80%. A Cburnett fica como no Lichess. Conjuntos em imagem: tools/peoes.py.
const pawnFit={0:[.80,.521,.488],1:[.79,.544,.494],2:[.77,.544,.505],3:[.76,.516,.482],4:[.70,.499,.499],5:[.81,.538,.477],7:[.70,.488,.488],8:[.83,.544,.527],9:[.85,.533,.510],10:[.99,.572,.505],11:[1,.572,.527],12:[1,.628,.505],13:[1,.600,.505],14:[.93,.561,.505],15:[.89,.532,.488],16:[.87,.555,.527],17:[.88,.550,.510],18:[.79,.538,.488],19:[.79,.544,.494],20:[.80,.550,.494],21:[.80,.544,.488],22:[.80,.544,.488],23:[.83,.577,.510],24:[.83,.577,.505],29:[.98,.628,.516],30:[1,.679,.533]}
const fitPawn=(svg,[s,from,to])=>svg.replace(/viewBox="([^"]+)"/,(_,b)=>{
 const [x,y,w,h]=b.split(/[ ,]+/).map(Number),r=v=>+v.toFixed(3)
 return 'viewBox="'+[x+w*(.5-.5/s),y+h*(from-to/s),w/s,h/s].map(r).join(' ')+'"'
})
function piece(type,color,style=cfg.pieceStyle){
 const i=Number.isInteger(style)&&pieceSets[style]?style:0
 const key=i+type+color
 if(!pieceCache.has(key)){
  const draw=[classicPiece,imperialPiece,bauhausPiece,engravingPiece,medalPiece,pixelPiece,cburnettPiece,corcelPiece][i]
  let result=!draw?drawnPiece(drawnSets[i-8][1],type,color):draw(type,i?color==='b':color)
  if(type==='p'&&pawnFit[i])result=fitPawn(result,pawnFit[i])
  pieceCache.set(key,result.replace('<svg ','<svg data-set="'+i+'" '))
 }
 return pieceCache.get(key)
}
