import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import native_narrative as n

def project(demo='Explorer'):
    return {'schema':1,'active':0,'scenes':[{'schema':1,'demo':demo,'title':'Lab','objects':[
        {'id':1,'kind':'Enemy'},{'id':2,'kind':'Relic'},{'id':3,'kind':'Solid'},
        {'id':4,'kind':'Decoration','body':{'trigger':True}},
        {'id':5,'kind':'Player'},{'id':6,'kind':'Exit'}]}]}

class NativeNarrativeTests(unittest.TestCase):
    def test_profiles(self):
        for p in ('sentinel','hunter','creature','civilian'):
            n.validate_ai(n.profile(p,'Explorer'),'Explorer')
        self.assertTrue(n.profile('civilian','Explorer')['social']['neutral'])
        self.assertEqual(n.profile('hunter','Explorer')['social']['hearing'],12.)
    def test_mission_variant(self):
        original=project();before=copy.deepcopy(original)
        p=n.mission_patch(1,3,'Aviso','Algo espera bajo el archivo.')
        out,r=n.apply(original,0,p)
        self.assertEqual(original,before);self.assertEqual(r['talks'],1);self.assertFalse(r['native_verified'])
        self.assertEqual(out['scenes'][0]['narrative']['talks'][0]['nodes'][0]['choices'][0]['grant'],3)
        self.assertNotIn('logic',out['scenes'][0])
    def test_profile_override(self):
        p=n.blank();p['agents']=[{'id':1,'profile':'hunter','overrides':{'social':{'faction':3},'detection':12}}]
        out,_=n.apply(project(),0,p);ai=out['scenes'][0]['objects'][0]['ai']
        self.assertEqual(ai['social']['faction'],3);self.assertEqual(ai['social']['hearing'],12)
    def test_wrong_role(self):
        p=n.mission_patch(2,0,'Aviso','Hola')
        with self.assertRaises(ValueError):n.apply(project(),0,p)
    def test_invalid_ai(self):
        for ov in ({'damage':51},{'detection':True},{'patrol':[[0,1]]},{'social':{'faction':9}}):
            p=n.blank();p['agents']=[{'id':1,'profile':'hunter','overrides':ov}]
            with self.subTest(ov=ov),self.assertRaises(ValueError):n.apply(project('Platformer'),0,p)
    def test_invalid_dialogue(self):
        p=n.mission_patch(1,0,'Aviso','Hola')
        p['talks'][0]['nodes'][0]['choices'][0]['next']=2
        with self.assertRaises(ValueError):n.apply(project(),0,p)
    def test_utf8_bounds(self):
        with self.assertRaises(ValueError):n.mission_patch(1,0,'ñ'*51,'Hola')
        with self.assertRaises(ValueError):n.mission_patch(1,0,'Aviso','Hola\n')
    def test_existing_talk_protected(self):
        p=n.mission_patch(1,0,'Aviso','Hola');out,_=n.apply(project(),0,p)
        with self.assertRaises(ValueError):n.apply(out,0,p)
        change=n.blank();change['agents']=[{'id':1,'profile':'hunter','overrides':{}}]
        with self.assertRaises(ValueError):n.apply(out,0,change)
    def test_rules(self):
        p=n.blank();p['rules']=[{'event':{'Collect':2},'requires':None,'once':True,'action':{'Open':3}},
                              {'event':{'Enter':4},'requires':None,'once':False,'action':{'Flag':{'slot':5,'value':True}}}]
        p['exit_flag']=5;out,r=n.apply(project(),0,p);self.assertEqual(r['rules'],2)
        self.assertEqual(out['scenes'][0]['logic']['exit_flag'],5)
        p['rules'][0]['action']={'Open':4}
        with self.assertRaises(ValueError):n.apply(project(),0,p)
    def test_invalid_event_and_action(self):
        for e,a in [({'Enter':2},{'Health':1}),({'Collect':2},{'Health':101}),({'Collect':2},{'Flag':{'slot':16,'value':True}}),({'Collect':2},{'Script':'x'})]:
            p=n.blank();p['rules']=[{'event':e,'requires':None,'once':True,'action':a}]
            with self.subTest(e=e,a=a),self.assertRaises(ValueError):n.apply(project(),0,p)
    def test_preserve_exit_flag(self):
        original=project();original['scenes'][0]['logic']={'rules':[],'exit_flag':1}
        p=n.blank();p['exit_flag']=2
        with self.assertRaises(ValueError):n.apply(original,0,p)
        out,_=n.apply(original,0,n.blank());self.assertEqual(out['scenes'][0]['logic']['exit_flag'],1)
    def test_unreachable_dialogue_warns(self):
        p=n.mission_patch(1,0,'Aviso','Hola');p['talks'][0]['nodes'].append(copy.deepcopy(p['talks'][0]['nodes'][0]))
        _,r=n.apply(project(),0,p);self.assertTrue(any('no accesibles' in x for x in r['warnings']))
    def test_gdd_literal(self):
        record={'validation':{'errors':[]},'sha256':'a'*64,'design':{'levels':[{'id':'entrada','objective':'Aprender la linterna.'}]}}
        with patch.object(n.designer,'load',return_value=record):
            p,e=n.gdd_mission('Demo','b'*32,'entrada',1,0)
            self.assertEqual(p['objectives'][0]['title'],'Aprender la linterna.')
            self.assertEqual(e['sha256'],'a'*64)
    def test_strict_patch(self):
        with self.assertRaises(ValueError):n.parse_patch('{"schema":1,"schema":2}')
    def test_export_and_stale_source(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();src=root/'source.json';dst=root/'derived.json';src.write_text(json.dumps(project()))
            original=src.read_bytes();_,sha=n.load_project(src);p=n.mission_patch(1,0,'Aviso','Hola')
            r=n.export(src,dst,0,p,expected_sha256=sha)
            self.assertEqual(r['sha256'],hashlib.sha256(dst.read_bytes()).hexdigest());self.assertEqual(src.read_bytes(),original)
            with self.assertRaises(ValueError):n.export(src,dst,0,p,expected_sha256=sha)
            src.write_bytes(original+b' ')
            with self.assertRaises(ValueError):n.export(src,root/'other.json',0,p,expected_sha256=sha)
