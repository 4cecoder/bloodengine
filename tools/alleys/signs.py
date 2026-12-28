"""Sharp horizontal runs from Noto Sans Bold (SIL OFL 1.1)."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from kit import Workshop,blue,red,china,light,teal,iron,gold

signs={
 'wait':'ESPERA  ↑','coffee':'CAFÉ  ↑','entry':'RECEPÇÃO  ↑','crew':'SÓ EQUIPE',
 'shopfront':'PADARIA SOL','menu':'PÃO  •  CAFÉ','hours':'6h – 19h','street':'Rua das Garças',
 'danger':'PERIGO','stop':'PARE','shore':'PRAIA  →','quiet':'SILÊNCIO','unit':'18',
 'delivery':'ENTREGAS','waste':'INFECTANTE','garden':'JARDIM','highvolt':'ALTA TENSÃO',
 'n20':'20','n22':'22','n24':'24','number':'42','clinic':'HOSPITAL','gas':'GÁS'}
def plates(lod):
    s=Workshop(lod)
    font=ImageFont.truetype('/usr/share/fonts/noto/NotoSans-Bold.ttf',(28,18,11)[lod])
    for name,text in signs.items():
        s.start(name)
        colour=red if name in ('stop','waste') else gold if name in ('highvolt','danger','gas') else teal if name in ('shopfront','menu','hours') else blue
        img=Image.new('L',(300,50))
        ImageDraw.Draw(img).text((0,0),text,font=font,fill=255)
        img=img.crop(img.getbbox())
        w,h=img.size
        scale=min(.19/h,1.5/w)
        if name=='stop':
            s.pipe(red,.38,(0,0,0),(0,0,.04))
            scale=.55/w
        else: s.panel(colour,0,0,.02,w*scale+.12,h*scale+.12,.04)
        ink=iron if colour==gold else light if colour==teal else china
        for j,row in enumerate(np.asarray(img)>110):
            for a,b in np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2):
                x0,x1=(a-w/2)*scale,(b-w/2)*scale
                y=(h/2-j)*scale
                u,v,q,r=(x0,y,.043),(x0,y-scale,.043),(x1,y-scale,.043),(x1,y,.043)
                s.mesh.extend([(u,v,q,ink),(q,r,u,ink)])
    return s.parts
