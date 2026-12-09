"""Run the shipped automated suite and write explicit local acceptance evidence."""
import argparse
import datetime as dt
import json
from pathlib import Path
import sys
import unittest
import uuid
import studio

ROOT=Path(__file__).resolve().parent


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'acceptance-results')
    args=p.parse_args(argv)
    folder=args.output/uuid.uuid4().hex;folder.mkdir(parents=True,exist_ok=False)
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),top_level_dir=str(ROOT/'tests'))
    with (folder/'tests.log').open('w',encoding='utf-8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    # Skips and expected failures are not counted as passes or accepted evidence.
    counts={'total':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'expected_failures':len(result.expectedFailures),'unexpected_successes':len(result.unexpectedSuccesses)}
    counts['passed']=counts['total']-sum(v for k,v in counts.items() if k!='total')
    complete=counts['total']>0 and counts['passed']==counts['total']
    report={'version':studio.VERSION,'timestamp':dt.datetime.now(dt.timezone.utc).isoformat(),'python':sys.version.split()[0],'platform':sys.platform,'status':'AUTOMATED_PASS' if complete else 'AUTOMATED_INCOMPLETE','counts':counts,'manual_pending':['Windows 11 y GUI','Codex y REA reales','OhMyGame real: game_use y generación autorizada','GitHub remoto, Actions y Pages','Jugabilidad, mando, audio y arte'],'stable_certified':False}
    studio.write_json(folder/'report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2));print('Informe:',folder)
    # Emit test IDs only; full traces remain in the artifact log.
    for category,items in [('FAIL',result.failures),('ERROR',result.errors),('SKIP',result.skipped),('EXPECTED_FAILURE',result.expectedFailures)]:
        for test,_ in items:print(category+': '+test.id())
    for test in result.unexpectedSuccesses:print('UNEXPECTED_SUCCESS: '+test.id())
    return 0 if complete else 1

if __name__=='__main__': raise SystemExit(main())
