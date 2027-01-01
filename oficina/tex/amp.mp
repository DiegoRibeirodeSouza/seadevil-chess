input mpchess-pieces;
outputtemplate := "%j-%c.eps";
prologues:=3;
beginfig(1);
draw _chess_mpchess_wK shifted (0,28.34646);
draw _chess_mpchess_wQ shifted (28.34646,28.34646);
draw _chess_mpchess_wB shifted (56.69292,28.34646);
draw _chess_mpchess_wN shifted (85.03938,28.34646);
draw _chess_mpchess_wR shifted (113.38584,28.34646);
draw _chess_mpchess_wP shifted (141.7323,28.34646);
draw _chess_mpchess_bK shifted (0,0);
draw _chess_mpchess_bQ shifted (28.34646,0);
draw _chess_mpchess_bB shifted (56.69292,0);
draw _chess_mpchess_bN shifted (85.03938,0);
draw _chess_mpchess_bR shifted (113.38584,0);
draw _chess_mpchess_bP shifted (141.7323,0);
setbounds currentpicture to unitsquare xscaled 170.07876 yscaled 56.69292;
endfig;
end
