// Conjuntos em SVG reunidos por tools/pecas.py: os de outros autores e os desenhados à parte para o Seadevil.
// O texto só é lido quando alguém escolhe um deles ou abre a Aparência.
const plainName=n=>n.toLowerCase().replace('ó','o').replace('á','a').replace('ã','a').replace('é','e')
const drawnSets=[
 ['Merida','merida','Armando Hernandez Marroquin · GPL 2 ou posterior'],['Chessnut','chessnut','Alexis Luengas · Apache 2.0'],
 ['Céltico','celtic','Maurizio Monge · MIT'],['Fantasia','fantasy','Maurizio Monge · MIT'],['Espacial','spatial','Maurizio Monge · MIT'],
 ['RhosGFX','rhosgfx','RhosGFX · CC0'],['Pagode','firi','James Faure · CC BY 4.0'],['Kiwen-suwi','kiwen-suwi','neverRare · CC BY 4.0'],
 ['Totoy','totoy','Kosal Sen · CC BY 4.0'],['Papel','papercut','Nikolay Anzarov · CC BY 4.0'],
 ...['Cordel','Nanquim','Marchetaria','Fórum','Forja'].map(n=>[n,plainName(n),'Desenhado pelo Codex para o Seadevil']),
 ...['Batalha','Abissal'].map(n=>[n,plainName(n),'Desenhado pelo Codex para o Seadevil']),
 ...['Staunton','Entalhe'].map(n=>[n,plainName(n),'Modelado no FreeCAD e no Blender pelo Codex para o Seadevil',true]),
 ...['Catenária','Nautilus'].map(n=>[n,plainName(n),'Esculpido por fórmulas matemáticas pelo Claude para o Seadevil',true]),
 ...['Áurea','Fibonacci'].map(n=>[n,plainName(n),'Desenhado por fórmulas matemáticas pelo Claude para o Seadevil']),
 ['Buril','buril','Gravura desenhada linha por linha pelo Codex para o Seadevil',true],
 ['Vapor','vapor','Máquinas modeladas no FreeCAD e no Blender pelo Claude para o Seadevil',true],
 ['Mármore','marmore','Esculpido pelo Claude para o Seadevil, a partir de um relevo gerado por inteligência artificial',true],
 ['Bronze','bronze','Esculpido no Blender pelo Codex para o Seadevil',true],
 ...['Vivo','Barroco'].map(n=>[n,plainName(n),'Imagens geradas por inteligência artificial e corpo em 3D esculpido pelo Claude para o Seadevil',true]),
 ...['Egito','Porcelana','Fossa','Sertão'].map(n=>[n,plainName(n),'Imagens geradas por inteligência artificial para o Seadevil',true]),
 ['Buxo','buxo','Desenhado pelo Claude e pelo Codex e torneado no Blender para o Seadevil',true],
 ...['Ébano','Jacarandá','Brasa','Lápis'].map(n=>[n,plainName(n),'Imagens geradas por inteligência artificial e corpo em 3D esculpido pelo Claude para o Seadevil',true]),
 ...['Regente','Salão'].map(n=>[n,plainName(n),'Imagens geradas por inteligência artificial pelo Codex para o Seadevil',true]),
 ['AlphaDia','alphadia','Ulrich Dirr e Eric Bentzen · LPPL 1.2 ou posterior',true],['SkakNew','skaknew','Ulrich Dirr · LPPL 1.2 ou posterior',true],
 ['MPchess','mpchess','Maxime Chupin · GPL 3',true],['Sahne','sahne','BarioIsCoding · MIT-0']
]
// Peças esculpidas: imagens na pasta arte/, uma de frente (2d) e outra para o tabuleiro inclinado (3d).
// Entram como fundo de um SVG vazio: o navegador guarda a imagem pronta, e redesenhar o tabuleiro não pisca.
const photoSets=['staunton','entalhe','catenaria','nautilus','buril','vapor','marmore','bronze','vivo','barroco','egito','porcelana','fossa','sertao','buxo','ebano','jacaranda','brasa','lapis','regente','salao','alphadia','skaknew','mpchess']
// Os que também têm imagem para o tabuleiro inclinado, usada quando não há placa de vídeo.
const photos3=['staunton','entalhe']
const photoFile=(set,type,color,view='2d')=>'arte/'+view+'/'+set+'/'+color+type.toUpperCase()+'.webp?v='+versao
const photosIn=new Set()
function usePhotos(set,view='2d'){
 if(photosIn.has(view+set)||!document.head)return
 photosIn.add(view+set)
 const css=document.createElement('style'),url=f=>'{background-image:url("'+f+'")}'
 css.textContent=[...'wb'].flatMap(c=>[...'kqrbnp'].map(t=>'.f-'+view+set+c+t+url(photoFile(set,t,c,view)))).join('')
 document.head.append(css)
 // Página levada sozinha para outro lugar, sem a pasta arte/: as peças desenhadas assumem.
 const probe=new Image()
 probe.onerror=()=>{if(!photoSets.includes(set))return;photoSets.length=0;pieceCache.clear();if(drawnSets[cfg.pieceStyle-8]?.[3])cfg.pieceStyle=0;cfg.view=0;draw();strips();say('Faltam as imagens destas peças: usando as desenhadas.')}
 probe.src=photoFile(set,'k','w',view)
}
function photoPiece(set,type,color,view='2d'){
 usePhotos(set,view)
 return '<svg class="foto f-'+view+set+color+type+'" viewBox="0 0 64 64" aria-hidden="true"></svg>'
}
// A imagem copiada do tabuleiro leva as peças dentro dela.
async function photoData(){
 const set=drawnSets[cfg.pieceStyle-8]?.[1],all={}
 if(photoSets.includes(set))await Promise.all([...'wb'].flatMap(c=>[...'kqrbnp'].map(async t=>{
  const f=photoFile(set,t,c),blob=await(await fetch(f)).blob()
  all[f]=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(blob)})
 })))
 return all
}
// Dentro de outro desenho (bolso do crazyhouse, imagem copiada) o fundo não vale: ali a peça entra como imagem.
function pieceIn(type,color,x,y,size,files){
 const set=drawnSets[cfg.pieceStyle-8]?.[1],box=' x="'+x+'" y="'+y+'" width="'+size+'" height="'+size+'" '
 if(!photoSets.includes(set))return piece(type,color).replace('<svg ','<svg'+box)
 const f=photoFile(set,type,color)
 return '<image'+box+'href="'+(files?.[f]||f)+'"/>'
}
let setArt=null
function drawnPiece(id,type,color){
 if(photoSets.includes(id))return photoPiece(id,type,color)
 if(!setArt&&!setArtText||drawnSets.find(s=>s[1]===id)?.[3])return classicPiece(type,color)
 setArt??=JSON.parse(setArtText)
 const [box,body]=setArt[id][color+type]
 return '<svg viewBox="'+box+'" aria-hidden="true">'+body+'</svg>'
}
