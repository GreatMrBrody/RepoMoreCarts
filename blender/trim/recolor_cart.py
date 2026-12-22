import numpy as np

def recolor(rgb, kind):
    if kind not in ('LONG','TALL'): raise ValueError('kind must be LONG or TALL')
    out=rgb.copy()
    target=np.array([222.,184.,44.] if kind=='LONG' else [38.,122.,138.],dtype=np.float64)
    for x0,y0,x1,y1 in ((132,804,640,878),(788,858,1024,942)):
        src=rgb[y0:y1,x0:x1].astype(np.float64)
        r,g,b=src[...,0],src[...,1],src[...,2]
        # Orange selection uses hue-like channel tests with a soft edge mask.
        strength=np.clip((r-g-12.)/28.,0.,1.)*np.clip((g-b-8.)/35.,0.,1.)
        strength*=np.clip((r-65.)/45.,0.,1.)
        # Preserve panel shading and dirt by scaling the target color by source luminance.
        lum=(.2126*r+.7152*g+.0722*b)/160.
        shade=np.clip(lum,.35,1.45)
        new=np.clip(target[None,None,:]*shade[...,None],0.,255.)
        blend=strength[...,None]
        out[y0:y1,x0:x1]=np.floor(src*(1.-blend)+new*blend+.5).clip(0,255).astype(np.uint8)
    return out