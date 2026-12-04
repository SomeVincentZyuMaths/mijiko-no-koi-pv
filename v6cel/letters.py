"""Use the verified V4.3 timings and phrase maps, with a narrower, B-specific typesetting area."""
from type43 import Press
from PIL import Image,ImageDraw

class Ink(Press):
    def paint6(self,key):
        if self.last==key:return None
        self.last=key;self.traces=[];self.im=Image.new('RGBA',(1920,1080));self.d=ImageDraw.Draw(self.im)
        if key[0]=='blank':return self.im
        if key[0]!='lyric':raise ValueError('Pilot contains no title cards')
        _,i,k=key;r=self.rows[i];jp=''.join(r['j']);ids=[k] if k>=0 else [];cids=r['map'][k] if k>=0 else []
        x=103;width=587;js=81 if len(jp)<6 else (68 if len(jp)<=13 else 61);cs=37;rs=29
        jj=self.wrap(r['j'],self.j,js,width);cc=self.wrap(r['c'],self.c,cs,width-8);rr=self.wrap(r['r'],self.rom,rs,width-7)
        jl=js+13;cl=49;rl=37;ht=js+(len(jj)-1)*jl+74+(len(cc)-1)*cl+53+(len(rr)-1)*rl
        base=(1080-ht)*.444+js*.88
        bot=self.paint_lines(jj,self.j,js,x,base,jl,'j',ids,'#382f3a','#92515a')
        self.d.line((x+3,bot+28,x+51,bot+28),fill='#ab7e7d',width=2)
        cb=self.paint_lines(cc,self.c,cs,x+2,bot+76,cl,'c',cids,'#584953','#864e56')
        self.paint_lines(rr,self.rom,rs,x+2,cb+52,rl,'r',ids,'#685760','#814b54')
        return self.im
