"""Relevo bilateral do cavalo. python3 -B cavalo3d.py, antes do torno."""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import RBFInterpolator
import desenha as D
sys.path.insert(0,str(D.A.parent/'seadevil-pecas-claude'))
from formas import rede  # extrator de superfície, sem modelos ou contornos

Q=6
N=100*Q
V,U=np.mgrid[:N,:N]/Q
def pontos(d):
    p=np.array([float(x) for x in re.findall(r'-?\d+\.?\d*',d)]).reshape(-1,2)
    t=np.linspace(0,1,120)[:,None]
    return np.vstack([(1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*e
                      for a,b,c,e in (p[i:i+4] for i in range(0,len(p)-1,3))])
def mascara(p,fecha):
    im=Image.new('L',(N,N))
    draw=ImageDraw.Draw(im)
    metodo=draw.polygon if fecha else draw.line
    metodo([tuple(q*Q) for q in p],fill=1)
    return np.asarray(im)>0
def risco(d,s):
    m=mascara(pontos(d) if isinstance(d,str) else d,False)
    return np.exp(-(nd.distance_transform_edt(~m)/(Q*s))**2)
def perfil(p,w,det,raio):
    m=mascara(p,True)
    d=nd.gaussian_filter((nd.distance_transform_edt(m)-nd.distance_transform_edt(~m))/Q,Q*.58)
    # Espessura elíptica nos bordos e variação suave até ao centro.
    w=w+det*np.clip(d/3,0,1)
    a=1-np.maximum(0,1-d/raio)**2
    return nd.gaussian_filter(w*w*a,Q*.28)

p=pontos(D.FRENTE+D.NUCA+D.DORSO)
guias=np.array([(8,53,7),(16,51,8),(19,59,6),(23,40,6.8),(31,31,9),
               (40,22,10),(44,39,13.3),(35,46,9.5),(55,28,10.7),(58,44,10),
               (66,34,11.5),(72,53,13),(82,53,10),(90,47,8),(85,67,12),
               (60,58,16),(41,62,16),(34,72,19),(57,74,23),(73,74,18)],float)
w=RBFInterpolator(guias[:,:2],guias[:,2],smoothing=.5)(np.c_[U.ravel(),V.ravel()]).reshape(U.shape).clip(5,24)
# Maxilar, osso nasal, bochecha, narina e lábio.
def oval(x,y,a,b,incl=0):
    return np.exp(-(((U-x)/a)**2+((V-y+incl*(U-x))/b)**2))
d=2.8*oval(44,39,7,6)-2.3*risco(D.MAXILAR,1.4)
d+=1.9*oval(24,39,10,3,.78)+1.8*oval(14,51,5,5)-3.3*oval(13.6,49.5,2.3,1.65,.3)
d-=1.8*risco('M13 57C17 57 20 54 23 51',.82)
r=np.hypot((U-35.5)/1.4,V-30+.18*(U-35.5))
d+=2.35*np.exp(-(r/1.95)**4)-1.45*np.exp(-((r-3)/.87)**2)
d+=1.65*risco('M28 29C31 25 37 23 42 26',1.7)
# Sulco contínuo e sete mechas curvas, mais fundas junto à raiz.
g=pontos(D.CRINA)
d-=3.25*risco(D.CRINA,1.4)
for j,i in enumerate([3,18,34,51,68,84,101]):
    a=g[i]
    b=a+[18-j*.85,4+1.32*j]
    t=np.linspace(0,1,100)[:,None]
    h=a*.52+b*.48+[1,-2.5]
    curva=(1-t)**2*a+2*t*(1-t)*h+t*t*b
    d+=1.15*risco(curva+[0,2.4],2.1)-2.35*risco(curva,1.06)
A=perfil(p,w,d,13)
# Duas orelhas em planos distintos, com concha interna.
orelhas=[]
for s,des in [(-1,'M34 24C34 19 31 14 33 12.5C40 13 44 18 46 24C43 27 39 27 34 24'),
              (1,'M41 23C44 17 51 13 56 13C56 18 54 22 51 25C47 26 43 26 41 23')]:
    orelhas.append((s,perfil(pontos(des),3.7,-1.7*oval(38 if s<0 else 51,17.5,2,3,.65*s),4.2)))
def une(a,b,k):
    return np.maximum(a,b)+np.maximum(0,k-np.abs(a-b))**2/(4*k)
def campo(x,y,z):
    def le(m):
        return nd.map_coordinates(m,[((90-z)*Q).ravel(),((x+50)*Q).ravel()],order=1,mode='nearest').reshape(x.shape)
    f=(le(A)-y*y)/26
    for s,m in orelhas:
        f=une(f,(le(m)-(y-s*(5.3+.24*(z-69)))**2)/7,1.35)
    # A sela arredondada penetra no disco do pé e funde-se ao pescoço.
    sela=(1-(x*x+y*y)/31.4**2-((z-11.1)/6.6)**2)*3.3
    return une(f,sela,3.9)
if __name__=='__main__':
    malha=rede(campo,(-47,-33,3),(46,33,81),.48)
    print(len(malha.v),malha.v.min(0),malha.v.max(0))
    np.savez_compressed(D.A/'cavalo.npz',v=malha.v,f=malha.f)
