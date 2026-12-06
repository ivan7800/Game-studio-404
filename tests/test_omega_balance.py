import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(shutil.which('node'), 'Node required')
class OmegaBalanceTests(unittest.TestCase):
    def test_deadline_sensitivity(self):
        r=subprocess.run(['node',str(ROOT/'omega'/'balance.mjs')],
                         capture_output=True,text=True,timeout=30,check=True)
        data=json.loads(r.stdout)
        self.assertEqual(data['status'],'REVIEW_REQUIRED')
        self.assertEqual(data['samples_per_policy'],64)
        self.assertEqual([x['budget'] for x in data['tiers']],[8,10,14,20])
        self.assertEqual([x['policies']['informed']['wins'] for x in data['tiers']],[0,64,64,64])
        self.assertEqual([x['policies']['idle']['wins'] for x in data['tiers']],[0,0,0,0])
        for tier in data['tiers']:
            pair=tier['paired']
            self.assertEqual(sum(pair[k] for k in ('both','only_informed','only_random','neither')),64)
            for policy in tier['policies'].values():
                self.assertEqual(policy['wins']+policy['not_won'],64)
        self.assertIn((8,'REFERENCE_NO_WINS'),[(x['budget'],x['code']) for x in data['findings']])
        self.assertIn((10,'NO_REFERENCE_SLACK'),[(x['budget'],x['code']) for x in data['findings']])
        for name in ('random','informed','idle'):
            wins=[x['policies'][name]['wins'] for x in data['tiers']]
            self.assertEqual(wins,sorted(wins))

    def test_reject_incomplete_evidence_and_alerts(self):
        source="""
import assert from 'node:assert/strict';
import {arena} from './omega/arena.mjs';
import {analyze,balance} from './omega/balance.mjs';
const a=arena([1,2,3]);
assert.deepEqual(balance([1,2,3]),balance([1,2,3]));
for(const b of [[],[10,8],[0],[21],[10,10],[1.2]])assert.throws(()=>analyze(a,b));
const broken=structuredClone(a);broken.policies.random.episodes[0].deterministic=false;
assert.throws(()=>analyze(broken));
const wrong=structuredClone(a);wrong.policies.random.episodes.reverse();
assert.throws(()=>analyze(wrong));
const short=structuredClone(a);short.policies.random.episodes.pop();assert.throws(()=>analyze(short));
const truncated=structuredClone(a);truncated.policies.random.episodes[0].outcome='truncated';assert.throws(()=>analyze(truncated));
// Synthetic report checks the reporting thresholds, not the real engine.
const synthetic=structuredClone(a);
for(const name of ['random','idle'])synthetic.policies[name].episodes=structuredClone(a.policies.informed.episodes);
const result=analyze(synthetic,[20]);
const codes=result.findings.map(x=>x.code);
assert.ok(codes.includes('IDLE_CAN_WIN'));assert.ok(codes.includes('RANDOM_HIGH_SUCCESS'));assert.ok(codes.includes('SMALL_SAMPLE'));
assert.equal(result.tiers[0].paired.advantage_pp,0);
"""
        subprocess.run(['node','--input-type=module','-e',source],cwd=ROOT,timeout=30,check=True)
