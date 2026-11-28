"""TOS local science engine. Browser worker or native Python. No network I/O."""
import json, math, warnings
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.stats import sigma_clip

MAX_PIXELS=16_000_000
MAX_TABLE_BYTES=64*1024*1024
_hdul=None

def finite(v):
    a=float(v)
    return a if math.isfinite(a) else None

def close():
    global _hdul
    if _hdul is not None:
        _hdul.close()
        _hdul=None

def open_file(path,max_pixels=16000000):
    global _hdul,MAX_PIXELS
    MAX_PIXELS=max(16000000,min(64000000,int(max_pixels)))
    close()
    _hdul=fits.open(path,memmap=False,lazy_load_hdus=False)
    rows=[]
    for i,h in enumerate(_hdul):
        hdr=h.header
        shape=[int(hdr.get('NAXIS'+str(j),0)) for j in range(int(hdr.get('NAXIS',0)),0,-1)]
        table=isinstance(h,(fits.BinTableHDU,fits.TableHDU))
        image=isinstance(h,(fits.PrimaryHDU,fits.ImageHDU,fits.CompImageHDU)) and len(shape) in (2,3)
        cols=[{'name':c.name,'format':str(c.format),'unit':str(c.unit or '')} for c in h.columns] if table else []
        rows.append({'index':i,'name':h.name,'kind':'table' if table else 'image' if image else 'other','shape':shape,'compressed':isinstance(h,fits.CompImageHDU),'columns':cols,'unit':str(hdr.get('BUNIT','')),'header':str(hdr)[:80000]})
    return rows

def _hdu(i):
    if _hdul is None: raise ValueError('Load a FITS file first')
    return _hdul[int(i)]

def image_data(i):
    h=_hdu(i)
    if not isinstance(h,(fits.PrimaryHDU,fits.ImageHDU,fits.CompImageHDU)): raise ValueError('Select an image HDU')
    shape=[int(h.header.get('NAXIS'+str(j),0)) for j in range(int(h.header.get('NAXIS',0)),0,-1)]
    if len(shape) not in (2,3) or math.prod(shape)>MAX_PIXELS or math.prod(shape)==0: raise ValueError('Image must be 2D or 3D, within this device's pixel/voxel budget')
    a=np.asarray(h.data)
    if a.shape!=tuple(shape): raise ValueError('Unexpected image shape')
    return a

def plane(i,z=0):
    h=_hdu(i)
    if not isinstance(h,(fits.PrimaryHDU,fits.ImageHDU,fits.CompImageHDU)): raise ValueError('Select an image HDU')
    shape=tuple(int(h.header.get('NAXIS'+str(j),0)) for j in range(int(h.header.get('NAXIS',0)),0,-1))
    if len(shape) not in (2,3) or math.prod(shape[-2:])>MAX_PIXELS or math.prod(shape)==0: raise ValueError('Selected plane exceeds device pixel budget')
    if len(shape)==3 and not 0<=int(z)<shape[0]: raise ValueError('Invalid cube channel')
    if isinstance(h,fits.CompImageHDU) and math.prod(shape)>MAX_PIXELS: raise ValueError('Large compressed cube exceeds safe decompression budget')
    return np.asarray(h.section[int(z),:,:] if len(shape)==3 else h.section[:,:],dtype=float)

def image_preview(i,z=0,stretch='asinh',palette='mono',projection='slice'):
    if projection=='mean' and int(_hdu(i).header.get('NAXIS',0))==3:
        a=image_data(i)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',RuntimeWarning)
            p=np.nanmean(np.where(np.isfinite(a),a,np.nan),axis=0,dtype=float)
    else: p=plane(i,z)
    h,w=p.shape
    step=max(1,math.ceil(max(h,w)/1000))
    sample=p[::step,::step]
    if not np.any(np.isfinite(sample)): raise ValueError('No finite display pixels')
    lo,hi=np.nanpercentile(np.where(np.isfinite(sample),sample,np.nan),[1,99])
    if hi<=lo: hi=lo+max(1,abs(lo)*1e-8)
    norm=np.clip((sample-lo)/(hi-lo),0,1)
    if stretch=='asinh': norm=np.arcsinh(10*norm)/np.arcsinh(10)
    elif stretch=='sqrt': norm=np.sqrt(norm)
    norm=np.nan_to_num(norm,nan=0,posinf=1,neginf=0)
    return {'width':sample.shape[1],'height':sample.shape[0],'original_width':w,'original_height':h,'step':step,'lo':finite(lo),'hi':finite(hi),'pixels':np.rint(norm[::-1]*255).astype(np.uint8).ravel().tolist(),'unit':str(_hdu(i).header.get('BUNIT','')),'projection':projection}

def spectral_axis(i,n):
    # Only use a separable spectral WCS corresponding to FITS axis 3.
    try:
        w=WCS(_hdu(i).header)
        if w.pixel_n_dim!=3 or w.world_n_dim!=3 or not w.has_spectral or w.wcs.spec<0: raise ValueError()
        if list(np.flatnonzero(w.axis_correlation_matrix[w.wcs.spec]))!=[2]: raise ValueError()
        s=w.spectral
        x=np.asarray(s.pixel_to_world_values(np.arange(n,dtype=float)),dtype=float)
        if x.shape!=(n,) or not np.all(np.isfinite(x)): raise ValueError()
        return x,str(s.world_axis_units[0] or ''),str(s.world_axis_physical_types[0] or 'Spectral coordinate')
    except Exception:
        return np.arange(1,n+1,dtype=float),'channel','Channel (spectral WCS unavailable)'

def cube_spectrum(i,x,y,radius=0):
    a=image_data(i)
    if a.ndim!=3: raise ValueError('Select a 3D cube')
    x,y,radius=int(x),int(y),int(radius)
    if radius<0 or radius>30 or not(0<=x<a.shape[2] and 0<=y<a.shape[1]): raise ValueError('Invalid aperture position or radius')
    ys,xs=np.ogrid[max(0,y-radius):min(a.shape[1],y+radius+1),max(0,x-radius):min(a.shape[2],x+radius+1)]
    mask=(xs-x)**2+(ys-y)**2<=radius**2
    p=np.asarray(a[:,max(0,y-radius):min(a.shape[1],y+radius+1),max(0,x-radius):min(a.shape[2],x+radius+1)],dtype=float)[:,mask]
    good=np.isfinite(p)
    counts=good.sum(axis=1)
    flux=np.divide(np.where(good,p,0).sum(axis=1),counts,out=np.full(len(counts),np.nan),where=counts>0)
    axis,unit,label=spectral_axis(i,len(flux))
    if len(flux)>50000: raise ValueError('Spectrum exceeds 50,000 channels')
    return {'x':[finite(v) for v in axis],'y':[finite(v) for v in flux],'counts':counts.tolist(),'xlabel':label,'xunit':unit,'ylabel':'Mean pixel value','yunit':str(_hdu(i).header.get('BUNIT','')),'note':'Mean of finite aperture pixels, not integrated flux; no background subtraction. Coordinates 0-based.'}

def table_spectrum(i,xcol,ycol,row=0,errcol=''):
    h=_hdu(i)
    if not isinstance(h,(fits.BinTableHDU,fits.TableHDU)): raise ValueError('Select a table HDU')
    if int(h.header.get('NAXIS1',0))*int(h.header.get('NAXIS2',0))+int(h.header.get('PCOUNT',0))>MAX_TABLE_BYTES: raise ValueError('Table exceeds 64 MB limit')
    if xcol==ycol: raise ValueError('Select distinct axis columns')
    def col(name):
        if name not in h.columns.names: raise ValueError('Column not found')
        a=h.data[name]
        # Fixed vector and variable-length numeric rows supported.
        if a.ndim>1 or a.dtype.kind=='O':
            if not 0<=int(row)<len(a): raise ValueError('Invalid vector row')
            a=np.asarray(a[int(row)])
        a=np.asarray(a)
        if a.ndim!=1 or a.dtype.kind not in 'iuf': raise ValueError('Only real numeric scalar/vector columns are supported')
        v=a.astype(float)
        null=h.columns[name].null
        if null is not None:
            try:
                column=h.columns[name]
                physical=float(null)*float(column.bscale or 1)+float(column.bzero or 0)
                v[a==physical]=np.nan
            except (ValueError,TypeError): pass
        return v,str(h.columns[name].unit or '')
    x,xu=col(xcol);y,yu=col(ycol)
    if len(x)!=len(y) or len(x)>100000: raise ValueError('Columns must have equal length, at most 100,000 samples')
    result={'x':[finite(v) for v in x],'y':[finite(v) for v in y],'xlabel':xcol,'ylabel':ycol,'xunit':xu,'yunit':yu,'note':'Original row order and units. Verify masks, quality flags and calibration.'}
    if errcol:
        e,eu=col(errcol)
        if len(e)!=len(y): raise ValueError('Uncertainty length mismatch')
        result['error']=[finite(v) if v>=0 else None for v in e];result['error_unit']=eu
    return result

def photometry(i,z,x,y,r,inner,outer,err=-1,dq=-1):
    p=plane(i,z)
    x,y,r,inner,outer=map(float,(x,y,r,inner,outer))
    if not all(map(math.isfinite,(x,y,r,inner,outer))) or not (1<=r<inner<outer<=100): raise ValueError('Require 1 ≤ aperture < sky inner < sky outer ≤ 100 pixels')
    h,w=p.shape
    if x-outer<-.5 or y-outer<-.5 or x+outer>w-.5 or y+outer>h-.5: raise ValueError('Aperture/annulus intersects image edge')
    xa,xb=max(0,int(math.floor(x-outer))),min(w,int(math.ceil(x+outer))+1)
    ya,yb=max(0,int(math.floor(y-outer))),min(h,int(math.ceil(y+outer))+1)
    cut=p[ya:yb,xa:xb]
    yy,xx=np.mgrid[ya:yb,xa:xb]
    dist=(xx-x)**2+(yy-y)**2
    valid=np.isfinite(cut)
    if int(dq)>=0:
        q=plane(dq,z)
        if q.shape!=p.shape: raise ValueError('DQ shape mismatch')
        valid &= q[ya:yb,xa:xb]==0
    # Fractional aperture area, 5x5 subpixel approximation.
    weight=np.zeros(cut.shape)
    for u in (-.4,-.2,0,.2,.4):
        for v in (-.4,-.2,0,.2,.4):
            weight+=((xx+u-x)**2+(yy+v-y)**2<=r*r)/25
    if np.any((weight>0)&~valid): raise ValueError('Masked/nonfinite pixels in source aperture; choose clean region')
    sky=cut[(dist>=inner*inner)&(dist<=outer*outer)&valid]
    if len(sky)<15: raise ValueError('Insufficient valid sky pixels')
    sky=np.asarray(sigma_clip(sky,sigma=3,maxiters=5,masked=True).compressed(),dtype=float)
    if len(sky)<15: raise ValueError('Insufficient sky pixels after clipping')
    bg=float(np.median(sky));noise=float(np.std(sky,ddof=1));area=float(weight.sum())
    flux=float(np.sum(np.where(valid,cut-bg,0)*weight))
    # Uncertainty of median sky, independent normal pixels approximation.
    sky_var=(1.2533*noise/math.sqrt(len(sky))*area)**2
    if int(err)>=0:
        e=plane(err,z)
        if e.shape!=p.shape: raise ValueError('ERR shape mismatch')
        e=e[ya:yb,xa:xb]
        if np.any((weight>0)&(~np.isfinite(e)|(e<0))): raise ValueError('Invalid aperture uncertainties')
        var=float(np.sum(np.where(weight>0,e,0)**2*weight**2))+sky_var
        method='Selected 1-sigma ERR image + estimated median sky uncertainty'
    else:
        var=float(np.sum(weight**2)*noise**2)+sky_var
        method='Background-only noise estimate; excludes source Poisson noise'
    sigma=math.sqrt(max(0,var))
    return {'net_sum':finite(flux),'uncertainty':finite(sigma),'snr':finite(flux/sigma) if sigma>0 else None,'sky_median':finite(bg),'sky_std':finite(noise),'sky_pixels':len(sky),'aperture_area_pixels':area,'image_unit':str(_hdu(i).header.get('BUNIT','')),'method':method,'warning':'Pixel-value sum, not calibrated flux; surface-brightness units require pixel solid angle. Assumes independent pixels; correlated noise and aperture corrections not included.'}


def differential(i,z,x,y,cx,cy,r,inner,outer,err=-1,dq=-1,reference_mag=None,reference_sigma=None):
    if math.hypot(float(x)-float(cx),float(y)-float(cy))<=2*float(outer):
        raise ValueError('Use nonoverlapping target and comparison sky annuli')
    target=photometry(i,z,x,y,r,inner,outer,err,dq)
    comparison=photometry(i,z,cx,cy,r,inner,outer,err,dq)
    a,b=target['net_sum'],comparison['net_sum']
    if a is None or b is None or min(a,b)<=0: raise ValueError('Both background-subtracted sums must be positive')
    delta=-2.5*math.log10(a/b)
    sigma=2.5/math.log(10)*math.hypot(target['uncertainty']/a,comparison['uncertainty']/b)
    result={'delta_magnitude':delta,'estimated_uncertainty_mag':sigma,'flux_ratio':a/b,'target':target,'comparison':comparison,'warning':'Same-image, same-band differential magnitude. Assumes comparable PSFs, no saturation, independent noise, and identical aperture corrections.'}
    if reference_mag is not None:
        m=float(reference_mag)
        if not math.isfinite(m): raise ValueError('Invalid comparison magnitude')
        result['estimated_target_magnitude']=m+delta
        if reference_sigma is not None:
            e=float(reference_sigma)
            if not math.isfinite(e) or e<0: raise ValueError('Invalid comparison magnitude uncertainty')
            result['estimated_target_magnitude_uncertainty']=math.hypot(sigma,e)
        else: result['warning']+=' Comparison magnitude uncertainty not provided.'
    return result

def dispatch(op,args):
    funcs={'open':open_file,'preview':image_preview,'spectrum':table_spectrum,'cube':cube_spectrum,'photometry':photometry,'differential':differential,'close':close}
    return json.dumps(funcs[op](**args),allow_nan=False)
