// Loopback-only server; never serves the checkout or public dist.
import {createServer} from "node:http";
import {readFileSync,lstatSync,readdirSync} from "node:fs";
import {resolve,relative,sep} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
import {records} from "../research.mjs";
import {WORKSPACE_ROUTES} from "./research_workspace_projection.mjs";
const root=fileURLToPath(new URL("../.research-workspace-preview/dist/",import.meta.url));
const parent=resolve(root,"..");
const routes=[...WORKSPACE_ROUTES,"/research/",...records.map(r=>r.route)];
const allowed=new Set([...routes.map(r=>r.slice(1)+"index.html"),...records.map(r=>"research/records/"+r.file),"styles.css","robots.txt","workspace-client.mjs","workspace-projection.mjs"]);
const mime={html:"text/html; charset=utf-8",css:"text/css; charset=utf-8",md:"text/plain; charset=utf-8",txt:"text/plain; charset=utf-8",mjs:"text/javascript; charset=utf-8"};
const headers={"Cache-Control":"no-store","X-Robots-Tag":"noindex, nofollow","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'"};
export function previewFiles(){
  for(const dir of [parent,root]){const st=lstatSync(dir);if(st.isSymbolicLink()||!st.isDirectory())throw Error("Unsafe preview directory");}
  const files=new Map();let total=0;
  function walk(dir){
    for(const e of readdirSync(dir,{withFileTypes:true})){
      const path=resolve(dir,e.name),name=relative(root,path).split(sep).join("/");
      if(e.isDirectory()){walk(path);continue;}
      if(!e.isFile()||!allowed.has(name))throw Error("Unexpected preview entry: "+name);
      const st=lstatSync(path);if(st.isSymbolicLink()||st.size>2*1024*1024)throw Error("Unsafe preview file");
      const data=readFileSync(path);total+=data.length;if(total>8*1024*1024)throw Error("Preview size limit");files.set(name,data);
    }
  }
  walk(root);if(files.size!==allowed.size)throw Error("Incomplete local preview");return files;
}
export async function startPreview(port=4175){
  if(!Number.isInteger(port)||port<0||port>65535)throw Error("Port");
  const files=previewFiles();
  const server=createServer((req,res)=>{
    const deny=(code=404)=>{res.writeHead(code,{...headers,"Content-Type":"text/plain; charset=utf-8"});res.end("Not available");};
    if(req.headers.host!=="127.0.0.1:"+server.address().port)return deny(403);
    if(!["GET","HEAD"].includes(req.method))return deny(405);
    if(typeof req.url!=="string"||!req.url.startsWith("/")||req.url.startsWith("//")||req.url.includes("%")||req.url.includes("\\")||req.url.includes("?")||req.url.includes("#")||req.url.split("/").some(s=>s==="."||s===".."))return deny();
    const name=req.url.endsWith("/")?req.url.slice(1)+"index.html":req.url.slice(1),bytes=files.get(name);
    if(!bytes)return deny();
    res.writeHead(200,{...headers,"Content-Type":mime[name.split(".").at(-1)]||"application/octet-stream","Content-Length":bytes.length});res.end(req.method==="HEAD"?undefined:bytes);
  });
  await new Promise((ok,fail)=>{server.once("error",fail);server.listen(port,"127.0.0.1",ok);});
  return {server,origin:"http://127.0.0.1:"+server.address().port};
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  const {origin}=await startPreview();console.log("Offline research workspace: "+origin+"/workspace/ (loopback only; not authenticated protection)");
}
