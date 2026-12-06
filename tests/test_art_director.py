import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import art_director as art

class ArtDirectorTests(unittest.TestCase):
    def test_assets_and_declared_rules(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            a=Image.new('RGBA',(8,4))
            a.paste((255,0,0,255),(0,0,4,4))
            a.save(root/'a.png')
            (root/'copy.png').write_bytes((root/'a.png').read_bytes())
            a.save(root/'different.png',compress_level=0)
            a.save(root/'wrong.gif',format='PNG')
            (root/'broken.png').write_bytes(b'invalid')
            Image.new('RGBA',(4,4)).save(root/'blank.png')
            r=art.scan(root,[p.name for p in root.iterdir()],{
                'a.png':{'width':9,'columns':2,'rows':1},
                'missing.png':{'width':8}})
            codes={f['code'] for f in r['findings']}
            self.assertTrue({'DIMENSION_MISMATCH','EMPTY_CELLS','EXACT_DUPLICATE','PIXEL_DUPLICATE',
                'FORMAT_MISMATCH','DECODE_ERROR','FULLY_TRANSPARENT','EXPECTED_ASSET_MISSING'}<=codes)
            self.assertEqual(r['status'],'BLOCKED')
            self.assertEqual(r['coverage'],'partial')
            self.assertEqual(next(a for a in r['assets'] if a['path']=='a.png')['grid']['empty_cells'],[1])

    def test_palette_animation_and_limits(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            a=Image.new('RGBA',(4,4),'red');b=Image.new('RGBA',(4,4),'blue')
            a.putpixel((1,1),(0,255,0,255));a.save(root/'color.png')
            a.save(root/'move.gif',save_all=True,append_images=[b],duration=[80,120],loop=0)
            r=art.scan(root,['color.png','move.gif'],{'color.png':{'max_colors':1},'move.gif':{'max_colors':2}})
            self.assertEqual(r['coverage'],'bounded')
            self.assertEqual(r['status'],'REVIEW_REQUIRED')
            self.assertEqual(next(x for x in r['assets'] if x['path']=='move.gif')['decoded_frames'],2)
            self.assertTrue({'COLOR_LIMIT','STATIC_RULE_NOT_APPLIED'}<={f['code'] for f in r['findings']})
            with patch.object(art,'MAX_DECODE_PIXELS',10):
                self.assertEqual(art.scan(root,['color.png'])['coverage'],'partial')
            with patch.object(art,'MAX_BYTES',5):
                self.assertEqual(art.scan(root,['color.png'])['findings'][0]['code'],'BYTE_LIMIT')

    def test_profile_and_unsafe_paths(self):
        for rules in ({'../a.png':{}},{'a.png':{'rows':1}},
                      {'a.png':{'width':True}},{'a.png':{'allow_empty_cells':True}},
                      {'a.png':{'max_colors':0}},{'a.png':{'unknown':1}}):
            with self.assertRaises(ValueError):art.normalize_profile({'schema':1,'assets':rules})
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.assertIsNone(art.safe_path(root,'../outside.png'))
            p=root/'profile.json'
            p.write_text('{"schema":1,"assets":{"a.png":{},"a.png":{}}}',encoding='utf-8')
            with self.assertRaises(ValueError):art.load_profile(p)
            r=art.scan(root,['../outside.png','missing.png'])
            self.assertEqual(r['coverage'],'partial')
            self.assertEqual(len(r['findings']),2)
