"""V8's unchanged karaoke; the seven new cards are hand-set in separate timed rows."""
from functools import lru_cache
from pathlib import Path
import os
from PIL import Image,ImageDraw,ImageFont
from timeline81 import HERE,CARDS
from feature import Ink,base,W,H,ramp
from letterpress import font_file

# font, size, x, baseline, text, ink; bounds between groups are 521 and 621 px.
D='#304c59'; M='#506a72'; S='#647770'
TEXT={
 'title81': [('title',101,102,486,'ミジ子の恋',D),('cn',49,105,588,'溞子的爱恋',M),('italic',42,107,670,'Daphnie in love',M)],
 'vocal81': [('jp',88,101,487,'いよわ',D),('jp',38,106,593,'歌声',S),('jp',48,224,595,'役ついな',D)],
 'author81':[('jp',41,102,487,'作詞・作曲・編曲',M),('jp',67,457,492,'いよわ',D),('italic',43,106,598,'Produced by Iyowa',M)],
 'festival81':[('jp',62,103,495,'無色透名祭3',D),('jp',38,502,495,'参加曲',M)],
 'release81':[('cn',42,104,491,'原曲发行',M),('pal',64,323,493,'2025.11.27',D),('phon',42,107,597,'℗',M),('pal',42,149,597,'2025 Igusuri Records',M)],
 'translation81':[('cn',43,104,492,'中文译词',M),('pal',61,319,495,'gurantouw',D),('cn',31,105,597,'歌词、译词及罗马音来源：网易云音乐',M)],
 'notice81':[('pal',37,104,486,'V8.1',M),('cn',62,230,492,'把话藏进袖口',D),('cn',40,105,590,'非官方二创 · 娱乐性质 · 非盈利',M),('cn',30,106,677,'如有侵权，请联系作品发布者。',M)]}
def facepath(k):
    wind=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    return {'jp':HERE/'stamps/MarginaliaJP.ttf','title':font_file('Title4'),'cn':base.CNFONT,'italic':wind/'palai.ttf','pal':font_file('pal'),'phon':wind/'times.ttf'}[k]
@lru_cache(None)
def face(k,s):return ImageFont.truetype(str(facepath(k)),s)
class Ink81(Ink):
    def state43(self,t):
        old=super().state43(t)
        if old[0][0]=='lyric':return old
        for k,a,b,ds in CARDS:
            if a<=t<b:
                e=ramp(t,a,a+.47);out=1.-ramp(t,b-.50,b);rows=tuple(ramp(t,a+d,a+d+.44) if d else 1. for d in ds)
                return (k,),e*out,-5.*(1.-e),0.,81,rows
        return ('blank',),0.,0.,0.,0,(1.,1.,1.)
    def page(self,key):
        if key[0] not in TEXT:return super().page(key)
        if key==self.last:return None
        self.last=key;self.traces=[];self.im=Image.new('RGBA',(W,H));self.d=d=ImageDraw.Draw(self.im)
        for f,s,x,y,text,ink in TEXT[key[0]]:d.text((x,y),text,font=face(f,s),fill=ink,anchor='ls')
        if key[0]!='festival81':d.line((106,516,159,515),fill='#a7bbb3',width=2)
        return self.im
COMPOSITE81='''#version 330
in vec2 uv;out vec4 result;uniform sampler2D scene,words;uniform float opacity,offset;uniform int card;uniform vec3 reveal;
void main(){vec2 st=vec2(uv.x-offset/1920.,1.-uv.y);float row=1.;
 if(card==81){row=st.y<521./1080.?reveal.x:(st.y<621./1080.?reveal.y:reveal.z);st.x-=(1.-row)*.0018;}
 vec4 t=texture(words,st);result=vec4(mix(texture(scene,uv).rgb,t.rgb,opacity*t.a*row),1.);}
'''
