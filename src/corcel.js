// Conjunto Corcel, desenhado a partir do cavalo do ícone: armadura e chama.
// As brancas são marfim com fogo dourado; as pretas, aço escuro com fogo azul.
const corcelTones=[
 {edge:'#2b2f38',body:'#f1ecda',lit:'#fffdf4',shade:'#c3bfae',deep:'#8d8b80',fire:['#b3420c','#f0861a','#ffc23f','#fff3bd']},
 {edge:'#0a0e16',body:'#354156',lit:'#7488a3',shade:'#202a3a',deep:'#121925',fire:['#123f9c','#1a86f0','#4fc6ff','#e0f8ff']}
]
function corcelPiece(t,dark){
 const c=corcelTones[+dark],fill=(d,color)=>shapePath(d,'fill="'+color+'" stroke="none"')
 const body=d=>shapePath(d,'fill="'+c.body+'"'),line=(d,w=1.5,color=c.edge)=>shapePath(d,'fill="none" stroke="'+color+'" stroke-width="'+w+'"')
 // Uma língua de fogo que nasce em (x,y). s inclina a ponta.
 const tongue=(x,y,w,h,s)=>'M'+x+' '+y+'C'+(x-w)+' '+y+' '+(x-w*1.05)+' '+(y-h*.42)+' '+(x-w*.45+s*.3)+' '+(y-h*.6)+'Q'+(x+s*.4)+' '+(y-h*.78)+' '+(x+s)+' '+(y-h)+'C'+(x+w*.5+s)+' '+(y-h*.66)+' '+(x+w*1.05)+' '+(y-h*.5)+' '+(x+w)+' '+(y-h*.26)+'Q'+(x+w*.9)+' '+y+' '+x+' '+y+'Z'
 const flame=(x,y,w,h,s=0)=>shapePath(tongue(x,y,w,h,s),'fill="'+c.fire[1]+'" stroke-width="1.7"')+fill(tongue(x+.2,y-.6,w*.62,h*.7,s*.7),c.fire[2])+fill(tongue(x+.2,y-.9,w*.32,h*.42,s*.4),c.fire[3])
 const base=body('M16 46.5H48Q50.5 46.5 50.5 49L49.8 51.5Q55 53.5 55 58.5Q32 61.5 9 58.5Q9 53.5 14.2 51.5L13.5 49Q13.5 46.5 16 46.5Z')+
  fill('M15.6 48H42Q36 50.6 15.2 50.4Z',c.lit)+fill('M50 52.6Q53.6 54.6 53.7 57.5Q47 58.5 40 58.8Q47 56 50 52.6Z',c.shade)+fill('M11 57Q12 54.4 15.6 53L27 53.6Q17 55 11 57Z',c.lit)+line('M14.4 51.6Q32 53.6 49.6 51.6',1.4)
 // O tronco se abre para a base; a luz vem da esquerda.
 const stem=body('M25 27H39Q39 39 46.5 46.5H17.5Q25 39 25 27Z')+fill('M26.6 28.5H30Q30 39 23.5 45.4H20.4Q26.6 38 26.6 28.5Z',c.lit)+fill('M37.7 28.5Q38 39 44 45.4H38Q35 38 35.4 28.5Z',c.shade)
 const collar=y=>body('M20.5 '+y+'H43.5Q45.5 '+(y+2.2)+' 43.5 '+(y+4.6)+'H20.5Q18.5 '+(y+2.2)+' 20.5 '+y+'Z')+fill('M21.4 '+(y+1.1)+'H35L33 '+(y+2.5)+'H20.8Z',c.lit)
 const forms={
  p:()=>flame(34,14,5,12.5,5)+stem+body('M32 9.5C41 9.5 44 16.5 43 23.5L38 29.5H26L21 23.5C20 16.5 23 9.5 32 9.5Z')+fill('M24 22C22.8 16 25.6 12 30 11.2Q27.4 15 27.4 23.6Z',c.lit)+fill('M41.6 22.6L37.4 28.2H33.4Q38 22 37.6 12.6Q42.4 15.6 41.6 22.6Z',c.shade)+
     fill('M23.6 19.4L30.6 21.4V24L24.6 22.4ZM40.4 19.4L33.4 21.4V24L39.4 22.4Z',c.edge)+line('M32 11V28.4',1.3)+collar(29),
  r:()=>flame(32,13.5,7.5,12.5,1.5)+body('M13.5 11H20.5V15.5H26.5V12H37.5V15.5H43.5V11H50.5V22.5L45 27.5L47 46.5H17L19 27.5L13.5 22.5Z')+
     fill('M15 12.5H18V21.5L22.5 26L21 45.2H18.6L20.4 26.8L15 21.8Z',c.lit)+fill('M49 12.5V21.8L43.6 26.8L45.4 45.2H39.4L39 27L43.6 22Z',c.shade)+line('M14 21.5H50M19.4 27.5H44.6',1.6)+
     shapePath('M32 31.5Q35.2 34 35.2 37V42.5H28.8V37Q28.8 34 32 31.5Z','fill="'+c.fire[1]+'" stroke-width="1.5"')+fill('M32 35Q33.7 36.6 33.7 38.6V41.4H30.3V38.6Q30.3 36.6 32 35Z',c.fire[3]),
  b:()=>flame(32,12.5,4.4,11.5,1.2)+stem+body('M32 9.5Q46 19 43.4 27.5L39.5 32H24.5L20.6 27.5Q18 19 32 9.5Z')+fill('M22.4 26.6Q20.6 20 29.6 12.8Q25.6 20 26.4 30.4H25Z',c.lit)+fill('M41.6 26.6L38.6 30.4H34.6Q39.6 23 36.6 14.8Q43.2 21 41.6 26.6Z',c.shade)+
     shapePath('M38.4 14.6L41 17.4L31.6 26.6L29.6 24.4Z','fill="'+c.fire[1]+'" stroke-width="1.4"')+fill('M38.4 16.2L39.4 17.3L31.7 24.9L30.9 24.1Z',c.fire[3])+collar(31),
  q:()=>flame(9,22.5,4.8,15.5,-1.6)+flame(20.5,19,4.8,16,-.8)+flame(32,17.5,5.2,17,.8)+flame(43.5,19,4.8,16,1.8)+flame(55,22.5,4.8,15.5,2.6)+
     body('M6 20.5Q9.5 23.5 12.5 20.5L20 31L17 17.5Q20.5 20.5 24 17.5L28.5 29L28.5 16Q32 19 35.5 16L35.5 29L40 17.5Q43.5 20.5 47 17.5L44 31L51.5 20.5Q54.5 23.5 58 20.5L47 46.5H17Z')+
     fill('M8 23.5Q9.6 24.6 11.2 24L20.4 36.5L21 45.2H18.2ZM19 20.5Q20.5 21.4 22 20.9L27.5 34L24 35ZM30 19Q31 19.5 32 19.4V34H29.8Z',c.lit)+fill('M56 23.5L45.8 45.2H38.6Q44 40 44.2 35.4ZM45 20.5L42.6 35L37.6 33.6L42.4 20.8Z',c.shade)+
     line('M17 39.5Q32 34 47 39.5',1.7)+shapePath('M32 36L35.2 39.8L32 43.6L28.8 39.8Z','fill="'+c.fire[1]+'" stroke-width="1.3"')+fill('M32 38L33.5 39.8L32 41.5L30.5 39.8Z',c.fire[3]),
  k:()=>flame(16.5,20.5,6.8,15.5,-3)+flame(47.5,20.5,6.8,15.5,4)+
     body('M17 46.5C4 32 8.5 18 19 18C26 18 30 21.5 32 26C34 21.5 38 18 45 18C55.5 18 60 32 47 46.5Z')+
     fill('M18.4 45C8.4 33 10.6 20.4 19 19.6Q13.5 26 20 36L21.6 45Z',c.lit)+fill('M45.6 45H37Q50 38 49.4 20.8Q56.8 28 45.6 45Z',c.shade)+
     line('M20.5 22Q28 25.5 29 36.5M43.5 22Q36 25.5 35 36.5',1.5)+line('M16 40Q32 34.5 48 40',1.7)+
     body('M29.5 2.2H34.5V7.2H39.5V12H34.5V22L36.4 26.5L32 32L27.6 26.5L29.5 22V12H24.5V7.2H29.5Z')+fill('M30.8 3.5H32.2V8.5H25.8V10H30.8Z',c.lit)+shapePath('M32 23L34 26.3L32 29L30 26.3Z','fill="'+c.fire[2]+'" stroke-width="1"'),
  n:()=>'<g transform="translate(.3 -.3) scale(1.75)">'+
     '<g stroke-width=".95">'+shapePath('M15.6 5.6C18.6 2.4 22 5 25.1 2.5Q24.5 4.2 22.9 4.7C26.9 4.8 27.7 8.4 32.7 6.7Q31.5 8.9 29.1 9.1C33.2 11 30.8 14.1 34.5 15.4Q32.6 15.9 30.7 14.6C32.8 18.7 27.8 20 29.8 25.6L22 27C26 17 21 8 14.6 6.6Z','fill="'+c.fire[1]+'"')+'</g>'+
     fill('M17 5.7C20 4 22 6 24 6C26.5 6.6 27.5 9 29.6 9.3C31 12 29 14 31 16.4C30.6 19 27.5 20 28 23.6L24.6 26C27.4 17 23 9 17 5.7Z',c.fire[2])+fill('M18.4 6.3C23 7 26 11.5 27.4 16Q27.4 19.5 25.7 24C27 16 23.6 9.6 18.4 6.3Z',c.fire[3])+
     '<g stroke-width="1.1">'+shapePath('M8.9 26.4C10.1 22.3 16.7 19 16.1 13.1Q14.9 16.5 11.2 16.5L8.1 20.1Q7.1 21.4 5.2 20.8L3.3 19.9L2.4 18.4Q1.7 17.3 3.9 14.8L6.5 9.2L6.1 8.1L9.8 5.6L8.6 1.9Q10.7 2.5 12.1 5.1L15.4 1.2L14.7 6.6C22.4 9.2 26.3 17.9 23.4 26.4Z','fill="'+c.body+'"')+'</g>'+
     fill('M7.3 8.7L10.7 6.4L13 6.5L7 14.6L4 18L3.5 17Q3.7 15.8 4.8 14.8Z',c.lit)+fill('M22.5 25.6C24.4 18.5 21.5 11.5 16 8.2C20 14 21 20 17 25.6Z',c.shade)+fill('M10.3 25.6C12 22.3 17.5 19.5 17 13.3C19.5 18.5 16 22.5 13.6 25.6Z',c.lit)+
     '<g stroke-width=".7">'+shapePath('M8.3 12.6Q11.3 13 13.4 9.3L9.2 10.9Z','fill="'+c.fire[1]+'"')+'</g>'+fill('M9.3 11.9Q11 11.7 11.9 10.6L9.7 11.3Z',c.fire[3])+line('M6.8 17.3L3 18.7',.8)+fill('M4.7 15.6L6 15.1L5.3 16.5Z',c.edge)+line('M16.1 13.1Q16.8 9.8 14.5 7.6',.8)+'</g>'
 }
 return svgPiece('<g stroke="'+c.edge+'" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">'+forms[t]()+base+'</g>')
}
