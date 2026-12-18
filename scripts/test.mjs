import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {indexNowProof} from './indexnow-proof.mjs';
const fixtureKey='0123456789abcdef0123456789abcdef';
assert.deepEqual(indexNowProof(true,{WAM_INDEXNOW_KEY:fixtureKey}),{path:fixtureKey+'.txt',body:fixtureKey});
assert.equal(indexNowProof(false,{WAM_INDEXNOW_KEY:fixtureKey}),null);
assert.equal(indexNowProof(true,{}),null);
for(const bad of ['../escape','abc','hello/world','0123456789\n','a'.repeat(129)])assert.throws(()=>indexNowProof(true,{WAM_INDEXNOW_KEY:bad}),/Invalid IndexNow proof/);
import {fileURLToPath} from 'node:url';
const cwd=fileURLToPath(new URL('../',import.meta.url));
if(Number(process.versions.node.split('.')[0])<22)throw new Error('Node.js 22+ required');
const candidates=process.platform==='win32'?[['py','-3'],['python'],['python3']]:[['python3'],['python']];
let python;
for(const [cmd,...args] of candidates){const p=spawnSync(cmd,[...args,'-c','import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)'],{cwd,stdio:'ignore'});if(!p.error&&p.status===0){python=[cmd,...args];break}}
if(!python)throw new Error('Python 3.9+ required');
function run(cmd,args,env){const r=spawnSync(cmd,args,{cwd,env,stdio:'inherit'});if(r.error||r.status!==0)process.exit(r.status||1)}
// Explicit local build simulations only: no deployment or authorization.
for(const [name,target,ref] of [['production-main','production','main'],['production-no-proof','production','main'],['production-other','production','unreviewed'],['preview','preview','public/test'],['local-default','','']]){
 const env={...process.env};delete env.VERCEL_ENV;delete env.VERCEL_GIT_COMMIT_REF;delete env.WAM_INDEXNOW_KEY;
 if(name!=='production-no-proof')env.WAM_INDEXNOW_KEY=fixtureKey;
 if(target)env.VERCEL_ENV=target;if(ref)env.VERCEL_GIT_COMMIT_REF=ref;
 console.log('Validating '+name);run(process.execPath,['build.mjs'],env);run(python[0],[...python.slice(1),'-X','utf8','scripts/validate.py'],env)
}
