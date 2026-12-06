import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]

class OmegaArenaTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node required')
    def test_paired_baselines_and_replays(self):
        result=subprocess.run(['node',str(ROOT/'omega'/'arena.mjs')],capture_output=True,text=True,timeout=30,check=True)
        data=json.loads(result.stdout)
        self.assertEqual(len(data['seeds']),64)
        self.assertEqual(data['status'],'REVIEW_REQUIRED')
        for policy in data['policies'].values():
            self.assertEqual(policy['wins']+policy['losses']+policy['truncated'],64)
            self.assertEqual(policy['replay_failures'],0)
        self.assertEqual(data['policies']['informed']['wins'],64)
        self.assertEqual(data['policies']['idle']['losses'],64)
        self.assertGreater(data['policies']['informed']['win_rate'],data['policies']['random']['win_rate'])

    @unittest.skipUnless(shutil.which('node'), 'Node required')
    def test_illegal_actions_and_reproducibility(self):
        source="""
import assert from 'node:assert/strict';
import {createGame} from './omega/pilot/game/engine.mjs';
import {episode,arena} from './omega/arena.mjs';
const a=createGame();a.reset(123);
const before=a.snapshot();assert.throws(()=>a.step('teleport'));
assert.deepEqual(a.state(),before);
a.step('right');a.restore(before);assert.deepEqual(a.state(),before);
assert.throws(()=>a.restore({...before,x:99}));
assert.throws(()=>episode(createGame,123,()=> 'teleport'));
assert.equal(episode(createGame,123,()=> 'wait',2).outcome,'truncated');
assert.deepEqual(arena([10,11]),arena([10,11]));
assert.throws(()=>arena([10,10]));
"""
        subprocess.run(['node','--input-type=module','-e',source],cwd=ROOT,timeout=30,check=True)
