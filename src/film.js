// OPTICAL LOVE LETTERS — deterministic 2.5D camera, specimen drawings and movable type.
const PI=Math.PI, TAU=2*PI,cl=(n,a=0,b=1)=>Math.max(a,Math.min(b,n)),lerp=(a,b,x)=>a+(b-a)*x,sm=x=>(x=cl(x))*x*(3-2*x),out=x=>1-(1-cl(x))**3,fract=x=>x-Math.floor(x),hash=n=>fract(Math.sin(n*78.233+3.5)*43758.5453);
const JP='"Yu Gothic", "Noto Sans JP", sans-serif',CN='"Microsoft YaHei", sans-serif',MON='Consolas, monospace',SER='Cambria, Georgia, serif';
// ground, ink, pigment, accent, annotation
const pal=[['#F4EBDA','#152E32','#A2C5B5','#AB3C24','#466660'],['#102E33','#FAEDD7','#4C9696','#FF9973','#A8CFC1'],['#F4BB9E','#402B36','#CC7667','#932C3B','#63434B'],['#DAEBDA','#173E44','#8EBAAE','#BD412F','#436A65'],['#2C2331','#FFF0D8','#8B697F','#FFB07E','#DABFC9']];
const sc=[// start, palette, illustration, chapter, camera move
 [0,0,0,'FIRST CONTACT',0],[8.3,1,1,'OPTICAL LOVE LETTERS',1],[20.6,0,0,'PLATE / 001',2],[31.18,3,1,'A DIFFERENT SCALE',0],[42.51,0,2,'AFTER SCHOOL',1],[57.63,2,3,'AT EYE LEVEL',2],[69.24,1,0,'OBSERVATION CONTINUES',3],[83.3,0,2,'FIELD TRAVERSE',1],[94.9,1,0,'INTO THE SAMPLE',2],[106.57,4,1,'ANONYMOUS NOTES',0],[118.22,0,2,'THE SCIENCE ROOM',1],[133.5,4,2,'BROKEN CLOCK',3],[144.76,3,1,'THE LAST SPRING',1],[156.74,1,0,'REFRACTION',2],[168.93,0,1,'A PROOF OF LIGHT',0],[180.24,2,3,'AT EYE LEVEL / II',2],[192.30,4,0,'TRANSLUCENT',3],[204.08,3,3,'LOVE ON A SLIDE',0],[211.6,0,2,'THE LAST BELL',2],[218.3,1,1,'AFTERIMAGE',1],[228.6,0,0,'RETURN TO SCALE',2],[237.5,1,0,'COLOPHON',0]];
export function createFilm(canvas,D){const g=canvas.getContext('2d',{alpha:false});const W=1600,H=900;
 const save=f=>{g.save();try{f()}finally{g.restore()}};
 function text(s,x,y,size,col,font=MON,weight=400,align='left'){g.font=`${weight} ${size}px ${font}`;g.fillStyle=col;g.textAlign=align;g.textBaseline='alphabetic';g.fillText(s,x,y)}
 function rule(x,y,X,Y,col,w=1){g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);g.strokeStyle=col;g.lineWidth=w;g.stroke()}
 function ellipse(x,y,rx,ry,col,w=1,rot=0,a=0,b=TAU){g.beginPath();g.ellipse(x,y,rx,ry,rot,a,b);g.strokeStyle=col;g.lineWidth=w;g.stroke()}
 function disc(x,y,r,col){g.beginPath();g.arc(x,y,r,0,TAU);g.fillStyle=col;g.fill()}
 function path(s,col,fill=false,w=1){const p=new Path2D(s);if(fill){g.fillStyle=col;g.fill(p)}else{g.strokeStyle=col;g.lineWidth=w;g.stroke(p)}}
 function cross(x,y,r,c){rule(x-r,y,x+r,y,c);rule(x,y-r,x,y+r,c)}
 function daphnia(t,P,phase=0){const [bg,ink,pig,hot]=P;save(()=>{g.rotate(-.17+.07*Math.sin(t*.95+phase));
 const body='M -65 -68 C -109 -46 -134 20 -112 85 C -99 126 -56 151 -17 149 L 50 196 L 27 143 C 95 125 116 69 105 8 C 97 -39 61 -66 21 -73 C -2 -87 -7 -110 -34 -112 C -56 -112 -69 -95 -65 -68 Z';path(body,pig,true);path(body,ink,false,2.5);
 path('M -53 -60 C -104 -7 -103 77 -58 117 C -11 157 66 125 80 75 C 99 21 80 -39 32 -53 C 12 -59 -17 -47 -34 -27',ink,false,2);
 path('M -42 -48 C -32 -29 -1 -25 12 0 C 42 65 -4 105 -46 99 C -63 97 -73 89 -78 76',ink,false,4);
 for(let i=0;i<9;i++){let y=-24+i*13;path(`M ${-64-i*.7} ${y} Q ${-22+i*.9} ${y+22} ${-12+i*1.4} ${y+1}`,ink,false,1.25)}
 disc(-41,-84,13,bg);disc(-40,-84,8.5,ink);disc(-42,-87,2.5,bg);for(let i=0;i<5;i++)ellipse(41+Math.sin(i*2)*15,3+i*15,9,12,ink,1.3,i*.6);
 for(let sign of [-1,1])save(()=>{g.translate(-61,-68);g.rotate(.095*Math.sin(t*3+phase)*sign);path(sign<0?'M 0 0 Q -45 -17 -78 -71 L -151 -107 M -78 -71 L -119 -140 M -98 -86 L -153 -119':'M 0 0 Q -5 -63 -35 -107 L -49 -178 M -35 -107 L -78 -166 M -44 -151 L -73 -190',ink,false,2.4)});
 for(let i=0;i<26;i++)disc(-45+hash(i+6)*114,-22+hash(i+39)*121,1.2,ink);
 });}
 function reticle(t,P,R=221){const [,ink,,hot]=P;ellipse(0,0,R,R,ink,1);ellipse(0,0,R+10,R+10,ink,.75);for(let i=0;i<72;i++){const a=i*TAU/72+t*.021,ri=R+(i%6===0?-15:-4);rule(Math.cos(a)*ri,Math.sin(a)*ri,Math.cos(a)*R,Math.sin(a)*R,ink,i%6===0?1.7:.7)}ellipse(0,0,R+16,R+16,hot,4,0,t*.16,t*.16+.71);}
 function plate(t,P){const [bg,ink,pig,hot]=P;save(()=>{g.rotate(-.3+.08*Math.sin(t*.19));for(let i=3;i>=0;i--){g.save();g.translate(i*14,-i*19);g.beginPath();g.roundRect(-203,-90,404,180,13);g.fillStyle=i===0?pig:bg;g.fill();g.strokeStyle=ink;g.lineWidth=i===0?2.3:1;g.stroke();if(i===0){ellipse(0,0,66,66,ink,1.3);g.save();g.scale(.29,.29);daphnia(t,P);g.restore();g.fillStyle=hot;g.fillRect(145,-88,32,177);for(let k=0;k<14;k++)rule(-188+k*8,70,-188+k*8,70+(k%4===0?12:5),ink);text('Fig. B',-178,-57,16,ink,SER)}g.restore()}})}
 function clock(t,P){const [,ink,pig,hot]=P;reticle(t,P,205);for(let i=0;i<12;i++){const a=i*TAU/12-PI/2;text(String(i||12),Math.cos(a)*172,Math.sin(a)*172+9,22,ink,SER,400,'center')}save(()=>{g.rotate(t*.21);rule(-30,0,138,0,hot,6);g.rotate(-t*.178+1.2);rule(-13,0,0,-92,ink,10)});disc(0,0,9,pig);disc(0,0,4,ink);ellipse(0,0,136,64,pig,1,-.6);}
 function world(t,S,k,P,bass){const [st,,mot,,move]=S,age=t-st,len=(sc[k+1]?.[0]||244)-st,u=cl(age/len),[,ink,pig,hot]=P;
 // A camera in plate coordinates. Near glass travels more than the printed focal plane.
 const x=[lerp(-80,28,sm(u)),lerp(-288,196,sm(u)),lerp(44,-52,sm(u)),Math.sin(u*PI*1.35)*85][move];
 const y=24*Math.sin(u*PI+move), zoom=[1.02+.09*u,.87+.28*u,1.37-.42*sm(u),1.05+.15*Math.sin(u*PI)][move]+.065*(1-out(age/.7));
 const roll=[-.035,.10*(.5-u),-.15*(1-sm(u)),.10*Math.sin(u*PI*1.5)][move];
 function plane(depth,fn){save(()=>{g.translate(1168-x*.16*depth,422-y*.65*depth);g.rotate(roll*depth);g.scale(zoom**depth,zoom**depth);fn()})}
 plane(.55,()=>{g.globalAlpha=.54;const sh=(x*.32)%63;for(let j=-7;j<9;j++)for(let h=-4;h<5;h++){const xx=j*63-sh,yy=h*63;if(xx*xx/217000+yy*yy/90000<1)cross(xx,yy,3,pig)}ellipse(15,-8,317,215,pig,1,-.41);});
 plane(1,()=>{if(mot===0){reticle(t,P,216);g.scale(.83,.83);daphnia(t,P)}else if(mot===1){ellipse(0,0,252,157,pig,1,-.5);plate(t,P)}else if(mot===2){clock(t,P)}else{ellipse(0,0,241,171,ink,1,-.13);rule(-244,0,244,0,pig);const a=sm((age-.1)/4.4),sc1=lerp(.16,.65,a),sc2=lerp(1.06,.65,a);save(()=>{g.translate(-101,0);g.scale(sc1,sc1);daphnia(t,P)});save(()=>{g.translate(103,0);g.scale(-sc2,sc2);daphnia(t,P,1.2)});disc(0,0,4,hot)}});
 plane(1.7,()=>{const dx=198+22*Math.sin(t*.23);rule(dx,-119,dx+59,-178,ink);rule(dx+59,-178,dx+135,-178,ink);disc(dx,-119,3.5,hot);text('FIG. '+String(k+1).padStart(2,'0'),dx+61,-186,13,ink,MON,600);const z=-235-8*bass;cross(z,150,11,hot);text('µm',z+15,155,16,ink,SER)});
 }
 const cuts=[{a:7.9,b:31.18,tag:'TITLE PLATE',a1:'ミジ子の恋',a2:'Optical Love Letters',small:'いよわ   /   役ついな'},{a:83.5,b:106.57,tag:'INTERLUDE  I',a1:'観測続行',a2:'The field traverse',small:'OPTICS DEPT.      PLATE  A—02'},{a:134,b:144.76,tag:'INTERLUDE  II',a1:'時計の標本',a2:'A stalled orbit',small:'STUDY OF MOTION      02 / 03'},{a:216.2,b:237.5,tag:'AFTERIMAGE',a1:'残像',a2:'Return to scale',small:'THE SPECIMEN     /     THE OBSERVER'},{a:237.5,b:244.1,tag:'COLOPHON',a1:'ミジ子の恋',a2:'Music by Iyowa',small:'VOICE  役ついな     /     UNOFFICIAL TYPOGRAPHIC FILM'}];
 function split(s){if(s.length<=11)return [s];const n=s.length/2;let best=0,score=-1e4;for(let i=Math.max(3,Math.floor(n)-3);i<=Math.min(s.length-3,Math.ceil(n)+3);i++){let q=-Math.abs(n-i)*1.3+(/[　 、]/.test(s[i-1])?7:0)+(/[のをにがでてとしら]/.test(s[i-1])?1.35:0)-(/[。、っゃゅょ」]/.test(s[i])?8:0);if(q>score){best=i;score=q}}return [s.slice(0,best).trim(),s.slice(best).trim()]}
 function draw(t){t=cl(t,0,244);g.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);g.globalAlpha=1;const k=Math.max(0,sc.findLastIndex(s=>s[0]<=t)),S=sc[k],P=pal[S[1]], [bg,ink,pig,hot,muted]=P,age=t-S[0],bass=D.env[Math.min(D.env.length-1,Math.floor(t*30))]?.[0]||0;g.fillStyle=bg;g.fillRect(0,0,W,H);
 // Printed page: top masthead, plate marks and fine ruler. Nothing is a player control.
 rule(70,87,1530,87,ink,1.4);text('MIJIKO   /   MICROSCOPIC STUDIES',70,63,17,ink,MON,600);text('いよわ  ×  役ついな',804,62,16,muted,JP,600,'center');text('OPTICAL LOVE LETTERS     Nº 01',1530,63,17,ink,MON,600,'right');
 g.save();g.beginPath();g.rect(46,96,1505,599);g.clip();world(t,S,k,P,bass);g.restore();
 const cue=D.lines.findLastIndex(v=>v.t<=t),v=D.lines[cue];const card=cuts.find(c=>t>=c.a&&t<c.b);const n=String(k+1).padStart(2,'0');
 // Instrumental travelling shots leave the lyric grid: pass through a giant printing plate,
 // rack across stacked glass, then land back on the stable reading plane at the vocal pickup.
 if(card&&card!==cuts[4]){const v=(t-card.a)/(card.b-card.a),z=sm(v),travel=card===cuts[1]||card===cuts[2];
 save(()=>{g.beginPath();g.rect(0,94,W,604);g.clip();g.fillStyle=bg;g.fillRect(0,94,W,604);
 g.save();g.globalAlpha=.22;g.translate(590-355*z,526+64*z);g.rotate(-.16+.09*z);text(card===cuts[0]?'01':card===cuts[1]?'02':card===cuts[2]?'03':'04',0,100,580,pig,SER,400);g.restore();
 g.save();g.translate(1325-220*z,448+34*Math.sin(v*PI*2));g.rotate(-.4+.72*z);let m=travel?1.77-.39*z:1.13+z*.68;g.scale(m,m);reticle(t,P,245);if(card===cuts[2])clock(t,P);else if(card===cuts[1])plate(t,P);else{g.scale(1.12,1.12);daphnia(t,P)}g.restore();
 for(let j=0;j<81;j++){let x=j*24-(v*250)%24;rule(x,680,x,680-(j%5===0?13:5),muted,.8)}
 const mask=g.createLinearGradient(0,0,882,0);mask.addColorStop(0,bg);mask.addColorStop(.48,bg+'ed');mask.addColorStop(1,bg+'00');g.fillStyle=mask;g.fillRect(0,93,882,588);
 text('⌖',856-100*z,251+30*z,39,hot,MON); });}
 const tag=(card?card.tag:S[3]);g.fillStyle=hot;g.fillRect(74,169,33,7);text(`${n}   /   ${tag}`,122,182,20,muted,MON,600);
 if(card){const u=out((t-card.a)/.58);save(()=>{g.globalAlpha=u;g.translate(0,27*(1-u));text(card.a1,65,427,card.a1.length<4?159:125,ink,JP,800);text(card.a2,75,513,61,hot,SER,400);text(card.small,79,581,21,muted,/[ぁ-龠]/.test(card.small)?JP:MON,600)});}else if(v){const age=t-v.t, a=out(age/.24),lst=split(v.j),max=Math.max(...lst.map(x=>x.length));let sz=Math.min(lst.length===1?130:91,805/max);if(max<=4)sz=Math.min(154,sz+17);
 // Set each glyph separately on arrival, then lock the baseline for the remaining phrase.
 const y0=lst.length===1?458:392;lst.forEach((line,row)=>{save(()=>{g.font=`800 ${sz}px ${JP}`;let dx=73;[...line].forEach((ch,j)=>{let q=out((age-j*.009-row*.038)/.22);let w=g.measureText(ch).width;save(()=>{g.globalAlpha=.08+.92*q;g.translate(dx+((cue%2===0)?-1:1)*(1-q)*17,y0+row*(sz*1.29)+(1-q)*35);g.rotate((cue%2===0?-1:1)*(1-q)*.09);text(ch,0,0,sz,ink,JP,800)});dx+=w})})});
 const R=v.r,rs=Math.min(25,1280/Math.max(1,R.length)*1.4);text(R,78,588,rs,muted,MON);g.fillStyle=hot;g.fillRect(78,610,38+60*a,3);}
 // Printed bilingual footnote; Chinese stays still while the Japanese focal plane changes.
 rule(72,708,1528,708,ink,1.2);if(card){text('FIELD NOTES',75,756,16,muted,MON,600);text(card===cuts[4]?'非官方文字影像  /  非营利二次创作':'光学観察録',74,814,35,ink,JP,600);text(card===cuts[0]?'I.  An encounter under glass.':card===cuts[4]?'END OF OBSERVATION':'Distance is a matter of scale.',card===cuts[4]?717:364,813,30,muted,SER)}else if(v){text(`TRANSLATION   /   ${String(cue+1).padStart(2,'0')} : ${D.lines.length}`,75,750,16,muted,MON,600);text(v.c,72,810,Math.min(42,1310/Math.max(v.c.length,1)),ink,CN,600)}
 const start=1324;for(let i=0;i<30;i++){let j=Math.max(0,Math.min(D.env.length-1,Math.floor(t*30)-29+i));let h=3+D.env[j][0]*27+D.env[j][1]*6;g.fillStyle=i>25?hot:muted;g.fillRect(start+i*6,807-h,3,h)}text('SIGNAL / AF',1502,835,12,muted,MON,400,'right');
 rule(74,857,1526,857,pig);g.fillStyle=hot;g.fillRect(74,856,1452*(t/244),2);for(const s of sc){let xx=74+1452*s[0]/244;rule(xx,858,xx,863,pig)}
 // Optical shutter sweeps across the field (not the captions) on major scene changes.
 if([1,5,7,11,15,19].includes(k)&&age<.34){save(()=>{g.beginPath();g.rect(0,96,W,603);g.clip();let xx=-590+2500*out(age/.34);g.translate(xx,0);g.transform(1,0,-.20,1,0,0);g.fillStyle=ink;g.fillRect(0,90,180,620);g.fillStyle=hot;g.fillRect(186,90,11,620)})}
 if(t>242){g.fillStyle=`rgba(12,30,32,${sm((t-242)/1.9)})`;g.fillRect(0,0,W,H)}
 }
 return draw;
}
