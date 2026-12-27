// node tests/visual.cjs > aparencia.svg
// Contact sheet generated directly from the app's artwork and palette definitions.
const fs=require('node:fs'),vm=require('node:vm')
const src=name=>fs.readFileSync('src/'+name,'utf8')
const {piece,pieceSets,palettes}=vm.runInNewContext('const cburnett='+fs.readFileSync('vendor/cburnett.json','utf8')+'\n'+src('pieces.js')+'\n'+src('sets.js')+'\n'+
 src('appearance.js').split('const customIndex')[0]+'\n;({piece,pieceSets,palettes})')
const defs=src('index.html').match(/<defs>[\s\S]*?<\/defs>/)[0]
let svg='<svg xmlns="http://www.w3.org/2000/svg" width="1728" height="1238" viewBox="0 0 864 619" font-family="DejaVu Sans,sans-serif">'+defs+
 '<rect width="864" height="619" rx="18" fill="#14181e"/>'+
 '<text x="30" y="44" fill="#7ce1bd" font-size="24" font-weight="bold">Gambito</text>'+
 '<text x="834" y="43" text-anchor="end" fill="#d7dfe8" font-size="16">Conjuntos de peças e tabuleiros</text>'
pieceSets.forEach((name,i)=>{
 const [board,a,b]=palettes[i]
 svg+='<g transform="translate('+(30+420*(i%2))+' '+(90+135*Math.floor(i/2))+')">'+
 '<text font-size="17" fill="#f4f7fb" font-weight="bold">'+name+'</text>'+
 '<text x="384" text-anchor="end" fill="#bec9d6" font-size="15">'+board+'</text>'+
 '<clipPath id="clip'+i+'"><rect y="13" width="384" height="64" rx="7"/></clipPath><g clip-path="url(#clip'+i+')">'
 for(let x=0;x<6;x++){
  const draw=piece('nqrkbp'[x],x<3?'w':'b',i)
  svg+='<g transform="translate('+x*64+' 13)"><rect width="64" height="64" fill="'+(x%2?a:b)+'"/>'+
   '<g transform="translate(2.88 2.88) scale(.91)">'+draw.slice(draw.indexOf('>')+1,-6)+'</g></g>'
 }
 svg+='</g></g>'
})
console.log(svg+'</svg>')
