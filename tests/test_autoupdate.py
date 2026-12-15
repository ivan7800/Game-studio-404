import hashlib
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import autoupdate as au


def fixture(tag=None, digest=None):
    v=au.version(au.studio.VERSION)
    tag=tag or ('v%d.%d.%d-rc.%d' % (v[0],v[1],v[2],v[4]+1))
    def asset(name,size):return {'name':name,'state':'uploaded','size':size,'browser_download_url':au.asset_url(tag,name)}
    exe=asset(au.installer_name(tag),128);exe['digest']=digest
    return {'tag_name':tag,'draft':False,'prerelease':au.version(tag)[3]<=0,'assets':[exe,asset('SHA256SUMS.txt',120)],'body':'release notes'}


def pe():
    b=bytearray(128);b[:2]=b'MZ';struct.pack_into('<I',b,60,64);b[64:70]=b'PE\0\0\x64\x86';return bytes(b)


class UpdateTests(unittest.TestCase):
    def test_omega_upgrade_from_rc29(self):
        c=au.select([fixture('v2.0.0-rc.1')],'1.0.0-rc.29')
        self.assertEqual(c.filename,'GAME-STUDIO-404-PRO-2.0.0-rc.1-Setup-x64.exe')
    def test_numeric(self):
        self.assertEqual(au.select([fixture('v1.0.0-rc.9'),fixture('v1.0.0-rc.100'),fixture('v1.0.0-rc.99')], '1.0.0-rc.8').tag,'v1.0.0-rc.100')
    def test_stable_priority(self):self.assertEqual(au.select([fixture('v3.0.0-rc.2'),fixture('v3.0.0')],'3.0.0-rc.1').tag,'v3.0.0')
    def test_stable_channel(self):self.assertIsNone(au.select([fixture('v1.1.0-rc.1')],'1.0.0'))
    def test_alpha_beta_rc_stable_order(self):
        tags=['3.1.0-alpha.1','3.1.0-alpha.2','3.1.0-beta.1','3.1.0-rc.1','3.1.0']
        self.assertEqual(sorted(tags,key=au.version),tags)
        self.assertEqual(au.installer_name('v3.1.0-alpha.2'),'GAME-STUDIO-404-PRO-3.1.0-alpha.2-Setup-x64.exe')
        for bad in ('3.1.0-alpha.0','3.1.0-beta.01','3.1.0-dev.1','3.1.0-alpha'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):au.version(bad)
    def test_channel_never_offers_less_mature(self):
        later=[fixture('v4.0.0-alpha.1'),fixture('v3.2.0-beta.1')]
        self.assertIsNone(au.select(later,'3.0.0-rc.7'))
        self.assertIsNone(au.select(later,'3.0.0',include_rc=True))
        self.assertIsNone(au.select([fixture('v4.0.0-alpha.1')],'3.1.0-beta.1'))
        self.assertEqual(au.select([fixture('v3.1.0-alpha.2')],'3.1.0-alpha.1').tag,'v3.1.0-alpha.2')
        self.assertEqual(au.select([fixture('v3.1.0-rc.1')],'3.1.0-alpha.1').tag,'v3.1.0-rc.1')
        self.assertIsNone(au.select([fixture('v3.1.0-alpha.2')],'3.1.0-alpha.1',include_rc=False))
    def test_prerelease_metadata_consistency(self):
        r=fixture('v3.1.0-beta.1')
        r['prerelease']=False
        self.assertIsNone(au.select([r],'3.1.0-alpha.1'))
    def test_no_downgrade(self):self.assertIsNone(au.select([fixture('v1.0.0-rc.26'),fixture('v1.0.0-rc.27')]))
    def test_draft(self):self.assertIsNone(au.select([{**fixture(),'draft':True}]))
    def test_missing_asset(self):
        r=fixture();r['assets'].pop();self.assertIsNone(au.select([r]))
    def test_duplicate(self):
        r=fixture();r['assets'].append(r['assets'][0]);self.assertIsNone(au.select([r]))
    def test_wrong_url(self):
        r=fixture();r['assets'][0]['browser_download_url']='https://evil.invalid/a.exe';self.assertIsNone(au.select([r]))
    def test_bad_digest(self):self.assertIsNone(au.select([fixture(digest='sha1:abc')]))
    def test_url(self):
        for url in ('http://github.com/a','https://github.com.evil.invalid/a','https://a@github.com/a','https://github.com:123/a','file:///tmp/x'):
            with self.subTest(url=url), self.assertRaises(ValueError):au.validate_url(url)
    def test_checksum_unique(self):
        n='test.exe';line=('a'*64+'  '+n+'\n').encode();self.assertEqual(au.checksum(line,n),'a'*64)
        for raw in (line+line, b'',line.replace(b'test.exe',b'other.exe')):
            with self.assertRaises(ValueError):au.checksum(raw,n)
    def test_verify_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=au.select([fixture()]);p=Path(tmp)/c.filename;p.write_bytes(pe());item=au.Download(c,p,hashlib.sha256(pe()).hexdigest());self.assertEqual(au.verify(item),p)
            p.write_bytes(pe()[:-1]+b'x')
            with self.assertRaises(ValueError):au.verify(item)
    def test_wrong_architecture(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=au.select([fixture()]);p=Path(tmp)/c.filename;b=bytearray(pe());b[68:70]=b'\x4c\x01';p.write_bytes(b)
            with self.assertRaises(ValueError):au.verify(au.Download(c,p,hashlib.sha256(b).hexdigest()))
    def test_consent(self):
        with self.assertRaises(ValueError):au.launch(None)
    def test_download(self):
        data=pe();digest=hashlib.sha256(data).hexdigest();c=au.select([fixture(digest='sha256:'+digest)])
        def stream(url,limit,sink):self.assertEqual(url,au.asset_url(c.tag,c.filename));sink(data);return len(data)
        with tempfile.TemporaryDirectory() as tmp,patch.object(au,'supported_windows',return_value=True),patch.object(au,'fetch',return_value=(digest+'  '+c.filename+'\n').encode()),patch.object(au,'stream',side_effect=stream):
            item=au.download(c,home=Path(tmp));self.assertEqual(au.verify(item),item.path)
            self.assertIn('ZoneId=3',Path(str(item.path)+':Zone.Identifier').read_text())
            with patch.object(os,'startfile',create=True) as launch:
                au.launch(item,approved=True);launch.assert_called_once_with(str(item.path),'open')
    def test_mismatch_blocks(self):
        c=au.select([fixture(digest='sha256:'+'a'*64)])
        with tempfile.TemporaryDirectory() as tmp,patch.object(au,'supported_windows',return_value=True),patch.object(au,'fetch',return_value=('b'*64+'  '+c.filename+'\n').encode()),patch.object(au,'stream') as stream:
            with self.assertRaises(ValueError):au.download(c,home=Path(tmp))
            stream.assert_not_called();self.assertFalse((Path(tmp)/'updates').exists())
    def test_incomplete_cleans(self):
        c=au.select([fixture()]);digest=hashlib.sha256(pe()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp,patch.object(au,'supported_windows',return_value=True),patch.object(au,'fetch',return_value=(digest+'  '+c.filename+'\n').encode()),patch.object(au,'stream',return_value=0):
            with self.assertRaises(ValueError):au.download(c,home=Path(tmp))
            self.assertEqual(list((Path(tmp)/'updates').iterdir()),[])
