// Public host-ownership proof; not an authentication credential.
export function indexNowProof(indexing, env=process.env) {
 if(!indexing) return null;
 const value=env.WAM_INDEXNOW_KEY;
 if(value===undefined||value==='') return null;
 if(value.length<8||value.length>128||/[^A-Za-z0-9-]/.test(value)) throw Error('Invalid IndexNow proof configuration');
 return {path:value+'.txt',body:value};
}
