"""Native Astropy fixture tests for TOS scientific engine."""
import gzip, importlib.util, pathlib, tempfile, math, unittest
import numpy as np
from astropy.io import fits
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('tos_science',ROOT/'site/science_engine.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
def fixture(path):
    yy,xx=np.mgrid[:80,:80]
    a=np.full((80,80),10.0)+np.where((xx-20)**2+(yy-20)**2<9,20.,0)+np.where((xx-60)**2+(yy-60)**2<9,10.,0)
    h=fits.ImageHDU(a,name='SCI');h.header['BUNIT']='count'
    e=fits.ImageHDU(np.ones_like(a),name='ERR')
    q=fits.ImageHDU(np.zeros_like(a,dtype=np.int16),name='DQ')
    cube=fits.ImageHDU(np.stack([a,a*2,a*3]),name='CUBE')
    cube.header['CTYPE3']='WAVE';cube.header['CUNIT3']='um';cube.header['CRPIX3']=1.;cube.header['CRVAL3']=1.;cube.header['CDELT3']=.2
    cols=[fits.Column(name='WAVELENGTH',format='3D',unit='um',array=[[1.,1.2,1.4]]),fits.Column(name='FLUX',format='3D',unit='Jy',array=[[2.,3.,4.]]),fits.Column(name='ERROR',format='3D',unit='Jy',array=[[.1,.2,.3]])]
    t=fits.BinTableHDU.from_columns(cols,name='SPECTRUM')
    c=fits.CompImageHDU(a.astype(np.int16),compression_type='RICE_1',name='COMPRESSED')
    meta=fits.BinTableHDU.from_columns([fits.Column(name='ROOTNAME',format='9A',array=['example']),fits.Column(name='EXTNAME',format='3A',array=['SCI'])],name='HDRTAB')
    fits.HDUList([fits.PrimaryHDU(),h,e,q,cube,t,c,meta]).writeto(path,overwrite=True)
def large_fixture(path):
    # Sparse but valid uncompressed FITS cube, >128 MiB. First plane contains zeros.
    h=fits.Header()
    for k,v in [('SIMPLE',True),('BITPIX',16),('NAXIS',3),('NAXIS1',2048),('NAXIS2',2048),('NAXIS3',20),('EXTEND',True)]:
        h[k]=v
    header=h.tostring(sep='',endcard=True,padding=True).encode('ascii')
    n=2048*2048*20*2
    with open(path,'wb') as out:
        out.write(header)
        out.truncate(len(header)+((n+2879)//2880)*2880)

class ScienceTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=pathlib.Path(self.temp.name)/'fixture.fits'
        fixture(self.path);self.info=s.open_file(self.path)
    def tearDown(self):
        s.close();self.temp.cleanup()
    def test_preview_and_compressed(self):
        self.assertEqual(self.info[6]['compressed'],True)
        np.testing.assert_array_equal(s.plane(1),s.plane(6))
        p=s.image_preview(6);self.assertEqual((p['width'],p['height']),(80,80));self.assertEqual(len(p['pixels']),6400)
    def test_large_cube_plane(self):
        path=self.path.with_name('large.fits');large_fixture(path)
        self.assertGreater(path.stat().st_size,128*1024*1024)
        s.open_file(path)
        self.assertEqual(s.plane(0,19).shape,(2048,2048))
        self.assertEqual(s.image_preview(0,19)['original_width'],2048)
        with self.assertRaises(ValueError):s.image_data(0)
    def test_user_dimensions_regression(self):
        path=self.path.with_name('oversized.fits')
        a=np.full((4127,4388),10,dtype=np.int16)
        a[2000:2003,2000:2003]=30
        fits.PrimaryHDU(a).writeto(path)
        del a
        s.open_file(path,max_pixels=16000000)
        p=s.image_preview(0)
        self.assertEqual((p['original_width'],p['original_height']),(4388,4127))
        self.assertLessEqual(max(p['width'],p['height']),1000)
        z=s.image_preview(0,zoom=8,cx=2001,cy=2001)
        self.assertGreater(z['x0'],0)
        self.assertGreater(z['y0'],0)
        self.assertAlmostEqual(s.photometry(0,0,2001,2001,5,8,13)['net_sum'],180.)
        with self.assertRaises(ValueError):s.plane(0)
    def test_wcs_and_period(self):
        path=self.path.with_name('wcs.fits')
        h=fits.PrimaryHDU(np.zeros((32,32)))
        for k,v in {'CTYPE1':'RA---TAN','CTYPE2':'DEC--TAN','CRPIX1':16.,'CRPIX2':16.,'CRVAL1':83.,'CRVAL2':-5.,'CDELT1':-.001,'CDELT2':.001,'RADESYS':'ICRS'}.items():h.header[k]=v
        h.writeto(path);s.open_file(path)
        w=s.pixel_world(0,15,15)
        self.assertAlmostEqual(w['ra_deg'],83.)
        self.assertAlmostEqual(w['dec_deg'],-5.)
        with self.assertRaises(ValueError):s.pixel_world(0,-1,5)
        t=np.linspace(0,30,180)+.03*np.sin(np.arange(180))
        y=3+np.sin(2*np.pi*t/2.5)
        result=s.periodogram(t,y,.5,5)
        self.assertAlmostEqual(result['candidate_period'],2.5,delta=.03)
        self.assertEqual(len(result['phase']),len(t))
    def test_gzip(self):
        z=self.path.with_suffix('.fits.gz')
        with gzip.open(z,'wb') as f:f.write(self.path.read_bytes())
        s.open_file(z);self.assertEqual(s.plane(6)[20,20],30)
    def test_cube(self):
        p=s.cube_spectrum(4,20,20)
        self.assertEqual(p['y'],[30.,60.,90.])
        self.assertEqual(p['xunit'],'m')
        np.testing.assert_allclose(p['x'],[1e-6,1.2e-6,1.4e-6])
        self.assertEqual(s.image_preview(4,projection='mean')['original_width'],80)
    def test_table(self):
        p=s.table_spectrum(5,'WAVELENGTH','FLUX',errcol='ERROR')
        self.assertEqual(p['x'],[1.,1.2,1.4]);self.assertEqual(p['y'],[2.,3.,4.]);self.assertEqual(p['error_unit'],'Jy')
    def test_photometry(self):
        p=s.photometry(1,0,20,20,5,8,13,2,3)
        self.assertAlmostEqual(p['net_sum'],500);self.assertEqual(p['sky_median'],10);self.assertGreater(p['snr'],0)
        d=s.differential(1,0,20,20,60,60,5,8,13,2,3,reference_mag=12,reference_sigma=.03)
        self.assertAlmostEqual(d['flux_ratio'],2);self.assertAlmostEqual(d['estimated_target_magnitude'],12-2.5*math.log10(2))
        with self.assertRaises(ValueError):s.photometry(1,0,1,1,5,8,13)
        with self.assertRaises(ValueError):s.differential(1,0,20,20,22,22,5,8,13)
if __name__=='__main__':
    import sys
    if len(sys.argv)>1 and sys.argv[1]=='--fixture':fixture(sys.argv[2])
    elif len(sys.argv)>1 and sys.argv[1]=='--large-fixture':large_fixture(sys.argv[2])
    else:unittest.main()
