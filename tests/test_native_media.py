import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import wave
from PIL import Image
import native_media as m

def glb(**extra):
    d={'asset':{'version':'2.0'},'scenes':[{}],'meshes':[{}],'buffers':[{'byteLength':4}],**extra}
    j=json.dumps(d).encode();j+=b' '*(-len(j)%4)
    return b'glTF'+struct.pack('<4I',2,28+len(j)+4,len(j),0x4e4f534a)+j+struct.pack('<2I',4,0x004e4942)+b'\0'*4

def png():
    b=io.BytesIO();Image.new('RGBA',(8,8),(80,70,60,255)).save(b,format='PNG');return b.getvalue()

def wav():
    b=io.BytesIO()
    with wave.open(b,'wb') as f:
        f.setparams((1,2,8000,0,'NONE','not compressed'));f.writeframes(b'\0'*160)
    return b.getvalue()

class NativeMediaTests(unittest.TestCase):
    def test_glb_header(self):self.assertEqual(m.glb_info(glb())['meshes'],1)
    def test_glb_external(self):
        for d in ({'images':[{'uri':'https://example.com/a.png'}]},{'extensions':{}},{'animations':[{}]}):
            with self.assertRaises(ValueError):m.glb_info(glb(**d))
    def test_glb_truncation(self):
        with self.assertRaises(ValueError):m.glb_info(glb()[:-1])
    def test_png_decode(self):self.assertEqual(m.png_info(png())['width'],8)
    def test_png_crc(self):
        b=bytearray(png());b[29]^=1
        with self.assertRaises(ValueError):m.png_info(b)
    def test_wav_pcm(self):
        r=m.wav_info(wav());self.assertEqual(r['sample_rate'],8000);self.assertFalse(r['runtime_assignable'])
    def test_wav_truncated(self):
        with self.assertRaises(ValueError):m.wav_info(wav()[:-2])
    def test_surface_ranges(self):
        for x in (True,-1,1.1,float('nan')):
            with self.assertRaises(ValueError):m.surface(x,.4)
        self.assertEqual(m.surface(.2,.8),{'metallic':.2,'roughness':.8})
    def test_derived_project(self):
        p={'schema':1,'active':0,'scenes':[{'demo':'Explorer','objects':[{'id':1,'kind':'Solid'}]}]}
        r=m.material_variant(p,0,1,.3,.4)
        self.assertNotIn('surface',p['scenes'][0]['objects'][0])
        self.assertEqual(r['scenes'][0]['objects'][0]['surface'],m.surface(.3,.4))
        p['scenes'][0]['objects'][0]['model']='models/a.glb'
        with self.assertRaises(ValueError):m.material_variant(p,0,1,.3,.4)
    def test_no_trust_no_copy(self):
        with patch.object(m,'library_asset') as asset:
            with self.assertRaises(ValueError):m.transfer('Demo','a'*32,'/bad')
            asset.assert_not_called()
    def test_audio_not_copied(self):
        with patch.object(m,'library_asset',return_value=(wav(),'.wav',{})):
            with self.assertRaises(ValueError):m.transfer('Demo','a'*32,'/bad',rights_reviewed=True)
    def test_copy_and_deduplicate(self):
        import hashlib
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();(root/'assets'/'textures').mkdir(parents=True)
            data=png();r={'sha256':hashlib.sha256(data).hexdigest()}
            with patch.object(m,'library_asset',return_value=(data,'.png',r)),patch.object(m,'Engine',return_value=SimpleNamespace(root=root)):
                a=m.transfer('Demo','a'*32,root,rights_reviewed=True)
                b=m.transfer('Demo','a'*32,root,rights_reviewed=True)
                path=root/'assets'/a['reference']
                self.assertEqual(path.read_bytes(),data);self.assertFalse(a['reused']);self.assertTrue(b['reused'])
                path.write_bytes(b'changed')
                with self.assertRaises(ValueError):m.transfer('Demo','a'*32,root,rights_reviewed=True)
