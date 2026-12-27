// Stable indexes keep the four boards saved by Seadevil 0.3.
const palettes=[
 ['Jade','#ebe9d7','#70928d'],['Nogueira','#f4dfbf','#b58b67'],
 ['Oceano','#e0e7ef','#718dab'],['Oliva','#ebe7ce','#869e61'],
 ['Terracota','#f4dfcf','#ad7269'],['Lavanda','#eae7f5','#867cab'],
 ['Café','#e8d5ba','#926847'],['Esmeralda','#daf1de','#43856e'],
 ['Ardósia','#dce4e9','#647383'],['Vinho','#f6e0de','#985267'],
 ['Índigo','#d8e4fa','#53669c'],['Grafite','#f5f5f5','#777777']
]
const customIndex=palettes.length
function cleanLook(o){
 const hex=(v,f)=>typeof v==='string'&&/^#[0-9a-f]{6}$/i.test(v)?v.toLowerCase():f
 const light=hex(o.light,'#ffe9ba'),dark=hex(o.dark,'#54849d')
 return {
  view:o.view===1?1:0,
  theme:Number.isInteger(o.theme)&&o.theme>=0&&o.theme<=customIndex?o.theme:0,
  pieceStyle:Number.isInteger(o.pieceStyle)&&pieceSets[o.pieceStyle]?o.pieceStyle:0,
  pieceSize:Number.isInteger(o.pieceSize)&&o.pieceSize>=75&&o.pieceSize<=100?o.pieceSize:91,
  shadows:o.shadows!==false,light,dark:light===dark?(light==='#ffffff'?'#595959':'#ffffff'):dark
 }
}
Object.assign(cfg,cleanLook(cfg))
function palette(o){return palettes[o.theme]||['Personalizado',o.light,o.dark]}
function lightLevel(hex){
 const channels=hex.slice(1).match(/../g).map(s=>parseInt(s,16)/255)
 const [r,g,b]=channels.map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
 return .2126*r+.7152*g+.0722*b
}
function paintLook(el,o){
 const [,a,b]=palette(o),set=(key,val)=>el.style.setProperty('--'+key,val)
 const ink=c=>lightLevel(c)>.18?'#101722':'#ffffff'
 set('light',a);set('dark',b)
 set('ink-light',ink(a));set('ink-dark',ink(b))
 set('piece-size',o.pieceSize+'%')
 set('piece-shadow',o.shadows?'drop-shadow(0 2px 1px #10172035)':'brightness(1)')
 // A pale rim keeps the dark silhouettes visible on very dark custom squares.
 set('edge-light',lightLevel(a)<.115?'drop-shadow(0 0 1.25px #fff)':'brightness(1)')
 set('edge-dark',lightLevel(b)<.115?'drop-shadow(0 0 1.25px #fff)':'brightness(1)')
}
const daylight=globalThis.matchMedia?.('(prefers-color-scheme:light)')
function theme(){
 paintLook(document.documentElement,cfg)
 document.documentElement.setAttribute('data-tone',cfg.tone===1||cfg.tone===2&&daylight?.matches?'light':'dark')
}
daylight?.addEventListener?.('change',theme)
function openAppearance(){
 let draft=cleanLook(cfg)
 const initial=new Chess()
 const boards=palettes.concat([['Personalizado']]).map(([name,a,b],i)=>
  '<button type="button" class="lookCard" id="boardOpt'+i+'"><i '+(i===customIndex?'id="customSwatch"':'style="--a:'+a+';--b:'+b+'"')+'></i>'+name+'</button>').join('')
 const card=i=>'<button class="lookCard setCard'+(solid3.includes(setId(i))?' solid':'')+'" id="setOpt'+i+'" title="'+esc(i===6?'Desenho de Colin M.L. Burnett, corpo em 3D esculpido a partir dele · GPL 2 ou posterior':drawnSets[i-8]?.[2]||'Desenhado para o Seadevil')+'"><span class="lookPair"><span class="sq dark">'+piece('n','w',i)+'</span><span class="sq">'+piece('k','b',i)+'</span></span>'+pieceSets[i]+'</button>'
 const others=i=>i===6||!!drawnSets[i-8]&&!/Seadevil/.test(drawnSets[i-8][2]),all=pieceSets.map((_,i)=>i)
 const sets='<b>Peças do Seadevil</b><div class="lookSets">'+all.filter(i=>!others(i)).map(card).join('')+'</div><b>Peças de outros autores</b><div class="lookSets">'+all.filter(others).map(card).join('')+'</div>'
 modal('Aparência',
  '<div id="looks"><div class="lookPreview"><div class="row"><b>Prévia</b><span class="spacer"></span>'+
  '<select aria-label="Posição da prévia" id="lookPosition"><option value="current">Posição atual</option><option value="start">Posição inicial</option></select></div>'+
  '<div id="lookBoard" class="mini" aria-hidden="true"></div>'+
  '<div class="lookSize"><label for="pieceScale">Tamanho das peças</label><output id="sizeValue" for="pieceScale"></output>'+
  '<input type="range" min="75" max="100" id="pieceScale"><label><input type="checkbox" id="pieceShadows"> Sombras</label></div></div>'+
  '<div class="lookOptions">'+options('lookView','Vista',['Plano','3D'],draft.view)+'<p class="soft" id="viewNote">Arraste fora das casas para girar o tabuleiro. A roda aproxima, o botão do meio move e o cubo do canto leva às vistas prontas. A tecla D troca de vista.<br><br>Aqui só entram os conjuntos com corpo em 3D. Os outros, como Egito e Porcelana, estão na vista Plano.</p>'+
  '<div id="flatThemes"><b>Tabuleiro</b><div class="lookThemes">'+boards+
  '<label class="tint">Claras<input id="tintLight" type="color"></label><label class="tint">Escuras<input id="tintDark" type="color"></label>'+
  '<button class="secondary" id="swapTints" title="Inverter as cores das casas">Inverter</button></div>'+
  '<small role="status" id="tintWarning" hidden></small></div>'+
  sets+'</div></div>'+
  '<div class="row lookActions"><button id="defaultLook">Restaurar padrão</button><span class="spacer"></span><button id="saveLook" class="primary">Aplicar</button></div>')
 function preview(){
  const position=$('lookPosition').value==='start'?initial:g
  let html=''
  for(let y=0;y<8;y++)for(let x=0;x<8;x++){
   const p=position.get(sq(x,y))
   html+='<div class="sq'+((x+y)%2?' dark':'')+'">'+(p&&!draft.view?piece(p.type,p.color,draft.pieceStyle):'')+'</div>'
  }
  $('lookBoard').className=draft.view?'tres':'mini'
  $('lookBoard').innerHTML=draft.view?'<div class="floor">'+html+'</div><canvas></canvas><div class="men">'+menOf(position,set3d(draft.pieceStyle))+'</div>':html
  if(draft.view){sceneStart();if(!scene.ready)loadCamera();if(scene.gl){$('lookBoard').querySelector('.men').innerHTML=menOf(position,set3d(draft.pieceStyle));paintInto($('lookBoard'),set3d(draft.pieceStyle))}}
 }
 function controls(){
  paintLook($('looks'),draft)
  $('pieceScale').value=draft.pieceSize
  $('sizeValue').textContent=draft.pieceSize+'%'
  $('pieceShadows').checked=draft.shadows
 }
 function refresh(){
  controls()
  const [,a,b]=palette(draft)
  $('flatThemes').hidden=!!draft.view;$('viewNote').hidden=!draft.view;$('looks').classList.toggle('deep',!!draft.view)
  for(let i=0;i<=customIndex;i++)$('boardOpt'+i).setAttribute('aria-pressed',String(i===draft.theme))
  pieceSets.forEach((name,i)=>$('setOpt'+i).setAttribute('aria-pressed',String(draft.view?setId(i)===set3d(draft.pieceStyle):i===draft.pieceStyle)))
  $('customSwatch').style.setProperty('--a',draft.light)
  $('customSwatch').style.setProperty('--b',draft.dark)
  $('tintLight').value=a;$('tintDark').value=b
  const warning=$('tintWarning')
  warning.hidden=Math.abs(lightLevel(a)-lightLevel(b))>=.12
  warning.textContent=a===b?'Escolha duas cores diferentes.':'O contraste entre as casas é baixo.'
  $('saveLook').disabled=a===b
  preview()
 }
 function tint(a,b){
  draft.theme=customIndex;draft.light=a;draft.dark=b;refresh()
 }
 $('lookPosition').onchange=preview
 $('lookView').onchange=()=>{draft.view=+$('lookView').value;refresh()}
 for(let i=0;i<=customIndex;i++)$('boardOpt'+i).onclick=()=>{draft.theme=i;refresh()}
 pieceSets.forEach((name,i)=>$('setOpt'+i).onclick=()=>{draft.pieceStyle=i;refresh()})
 $('tintLight').oninput=$('tintDark').oninput=()=>tint($('tintLight').value,$('tintDark').value)
 $('swapTints').onclick=()=>tint($('tintDark').value,$('tintLight').value)
 $('pieceScale').oninput=()=>{draft.pieceSize=+$('pieceScale').value;controls()}
 $('pieceShadows').onchange=()=>{draft.shadows=$('pieceShadows').checked;controls()}
 $('defaultLook').onclick=()=>{draft=cleanLook({});choose('lookView',0)}
 $('saveLook').onclick=()=>{
  if($('saveLook').disabled)return
  Object.assign(cfg,cleanLook(draft))
  put('cfg',cfg);theme();closeModal();draw();strips()
 }
 refresh()
}
$('appearance').onclick=openAppearance
