import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(shutil.which('node'), 'Node required')
class OmegaBugHunterTests(unittest.TestCase):
    def test_bounded_exploration(self):
        r=subprocess.run(['node',str(ROOT/'omega'/'bug-hunter.mjs')],
                         capture_output=True,text=True,timeout=60,check=True)
        report=json.loads(r.stdout)
        self.assertEqual(report['status'],'PASS_BOUNDED')
        self.assertEqual(report['findings'],[])
        self.assertEqual(len(report['results']),8)
        self.assertGreater(report['states'],100)
        self.assertGreater(report['transitions'],report['states'])
        self.assertEqual(report['replays'],report['states'])
        for result in report['results']:
            self.assertTrue(result['complete'])
            self.assertGreater(result['terminal']['won'],0)
            self.assertGreater(result['terminal']['lost'],0)

    def test_mutations_and_replay(self):
        source="""
import assert from 'node:assert/strict';
import {createGame} from './omega/pilot/game/engine.mjs';
import {hunt,reproduce} from './omega/bug-hunter.mjs';
const run=factory=>hunt({factory,seeds:[42]});
const stuck=()=>{const g=createGame();return {...g,step(id){if(id==='right')return g.state();return g.step(id);}}};
const missing=()=>{const g=createGame();return {...g,legalActions:()=>g.legalActions().filter(a=>a.id!=='right')}};
const loose=()=>{const g=createGame();return {...g,step(id){if(id==='__invalid__')return g.state();return g.step(id);}}};
const restore=()=>{const g=createGame();return {...g,restore:()=>g.state()}};
for(const [factory,code] of [[stuck,'TRANSITION_MISMATCH'],[missing,'LEGAL_ACTION_MISMATCH'],
  [loose,'ILLEGAL_ACTION_ACCEPTED'],[restore,'RESTORE_MISMATCH']]){
  const r=run(factory);
  assert.equal(r.status,'FAIL');assert.equal(r.findings[0].code,code);
  assert.equal(r.findings[0].seed,42);
}
assert.equal(hunt({seeds:[42],maxStates:1}).status,'INCONCLUSIVE');
const r=reproduce(42,['right','right','wait']);
assert.equal(r.frames.length,4);assert.equal(r.frames.at(-1).turn,3);
assert.deepEqual(r,reproduce(42,['right','right','wait']));
assert.equal(reproduce(42,['left']).rejected,'left');
assert.throws(()=>hunt({seeds:[1,1]}));
assert.throws(()=>reproduce(-1,[]));
"""
        subprocess.run(['node','--input-type=module','-e',source],cwd=ROOT,timeout=30,check=True)
