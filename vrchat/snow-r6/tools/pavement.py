"""Tileable 8 m asphalt. Fractal height statistics and varying water retention, not photos."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,zoom
from PIL import Image
size=2048
r=np.random.default_rng(78129)
def noise(n):
 a=r.standard_normal((n,n)).astype('f')
 return zoom(a,size/n,order=3,mode='grid-wrap',grid_mode=True)
a=noise(5)+noise(10)*.61+noise(18)*.33+noise(45)*.22+noise(180)*.065
stone=noise(600)*10+noise(1240)*6+noise(2048)*5
edge=np.clip(.8-a*6,0,1)
grey=127+stone*(.94-edge*.47)+a*7+noise(142)*3
wet=139+edge*94+noise(390)*3-stone*.42
rgb=np.dstack([grey*.97,grey,grey*1.025,wet])
p=Path(__file__).resolve().parents[1]/'Unity/Assets/City/Textures/Asphalt.png'
Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(p)

