// Original Staunton silhouettes, drawn on a 64-unit grid.
function classicPiece(type,color){
 const dark=color==='b',ink=dark?'#10151e':'#171d27', line=dark?'#a3acbb':ink;
 const band='<path d="M15 48h34l4 7q1 3-2 3H13q-3 0-2-3z"/><path d="M17 43h30q5 2 2 6H15q-3-4 2-6Z"/>';
 const foot='<path stroke="'+line+'" stroke-width="1.65" fill="none" d="M16 49h32M15 54h34"/>';
 const shape={
 p:'<path d="M13 54q0-6 7-9c4-3 5-8 5-12h-4q-3-3 1-6h4a10 10 0 1 1 12 0h4q4 3 1 6h-4c0 4 1 9 5 12q7 3 7 9v3H13Z"/><path stroke="'+line+'" fill="none" d="M23 33h18M17 50h30"/>',
 r:'<path d="M13 8h9v7h6V8h8v7h6V8h9v14l-7 6 2 17H18l2-17-7-6Z"/><path stroke="'+line+'" d="M15 22h34M21 28h22"/>'+band+foot,
 b:'<path d="M19 45q7-6 6-11c-18-8-2-22 7-27 9 5 25 19 7 27q-1 5 6 11Z"/><circle cx="32" cy="7" r="4"/><path stroke="'+line+'" d="m38 15-8 11M23 34h18M25 38h14"/>'+band+foot,
 n:'<path d="M15 45q0-7 8-12 10-6 9-11l-7 6-10 6q-4 1-7-6L20 12l-1-7 9 4C44 6 55 25 48 45Z"/><path fill="none" stroke="'+line+'" stroke-width="2" d="M33 14q14 6 10 25M11 28l2-1"/><circle fill="'+line+'" stroke="none" cx="23" cy="18" r="2.2"/>'+band+foot,
 q:'<path d="M17 44 7 17l14 12-2-17 10 15 3-20 4 20 10-15-3 17 14-12-10 27Z"/>'+[[7,16],[19,11],[32,7],[46,11],[57,16]].map(([x,y])=>'<circle cx="'+x+'" cy="'+y+'" r="3.3"/>').join('')+'<path stroke="'+line+'" fill="none" d="M16 37q16-7 32 0M18 41q14-6 28 0"/>'+band+foot,
 k:'<path d="M32 4v14m-6-9h12" stroke-width="4"/><path d="M18 45C-2 22 15 13 25 23q7-18 14 0C49 13 66 22 46 45Z"/><path d="M25 23q7 9 7 14 0-5 7-14M17 39q15-6 30 0" fill="none" stroke="'+line+'"/>'+band+foot
 };
 return '<svg viewBox="0 0 64 64" aria-hidden="true"><g stroke="'+ink+'" fill="url(#'+(dark?'black':'white')+')" stroke-width="2.45" stroke-linecap="round" stroke-linejoin="round">'+shape[type]+'</g></svg>'
}
