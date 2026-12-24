// Read-only editorial context derived from the released ecosystem directory.
// Owner: OpenRGD/openrgd.org @ 4d4857343ea73b6a4fbbd95ca69e5f2198a2ef81
// data/ecosystem/directory.v1.json · Git blob 02699ca0d24bea0fb6d7a5b68d96d09b231604e1
// No identity, membership, publication or execution authority is assigned here.
const hubs=Object.freeze([
 {name:'OpenRGD Ecosystem',url:'https://openrgd.org/ecosystem',context:'Technical standards, research directions and source authorities.'},
 {name:'Italia Robotica — institutional and applied research',url:'https://italiarobotica.it/ecosistema-openrgd',context:'The laboratory and physical robotics perspective (Italian).'}
]);
const roles={
  "research": {
    "path": "/governance/",
    "heading": "World Action Model research in the OpenRGD ecosystem",
    "lead": "Predictive action selection is a specific scientific question. OpenRGD describes the technical context and Italia Robotica provides an applied research setting. Related initiatives can inform prospective study design without supplying confirmatory WAM evidence.",
    "links": [
      {
        "name": "BodySchema",
        "url": "https://bodyschema.org/",
        "context": "Body representation defines part of the state a predictive model may need to describe."
      },
      {
        "name": "VLA Policies",
        "url": "https://github.com/OpenRGD/vlapolicies.org",
        "context": "Workload-dependent policy selection provides a complementary evaluation question; it is not evidence for the WAM hypothesis."
      }
    ]
  },
  "knowledge": {
    "path": "/methodology/",
    "heading": "Knowledge within the OpenRGD ecosystem",
    "lead": "A model taxonomy is useful when it preserves the meaning and scope of its terms. The broader ecosystem connects this vocabulary with robot description and scientific terminology while keeping each source responsible for its own definitions.",
    "links": [
      {
        "name": "OpenRGD",
        "url": "https://openrgd.org/openrgd",
        "context": "Robot descriptions and semantic contracts provide technical context for model terminology."
      },
      {
        "name": "OpenRGD Glossary",
        "url": "https://github.com/OpenRGD/rgd-glossary",
        "context": "The terminology project is a complementary source initiative, not a released or authoritative WAM vocabulary."
      }
    ]
  },
  "run": {
    "path": "/reproducibility/",
    "heading": "Reproducibility within the OpenRGD ecosystem",
    "lead": "An execution record needs explicit conditions and traceable evidence. OpenRGD and Italia Robotica supply complementary engineering and laboratory context; neither a directory link nor a proposed protocol grants hardware access or establishes physical reproducibility.",
    "links": [
      {
        "name": "SimToReal",
        "url": "https://simtoreal.org/",
        "context": "Simulation-to-physical transfer raises questions about matched conditions and evidence provenance."
      },
      {
        "name": "Italia Robotica",
        "url": "https://italiarobotica.it/lab",
        "context": "The lab is the applied context for robot platforms, tools and physical evidence; it does not authorize runs."
      }
    ]
  }
};
const anchor='openrgd-ecosystem';
export function ecosystemPath(role){const row=roles[role];if(!row)throw Error('Unknown ecosystem role');return row.path+'#'+anchor;}
export function ecosystemSection(role,path,esc){
 const row=roles[role];if(!row)throw Error('Unknown ecosystem role');if(path!==row.path)return '';
 const links=[...hubs,...row.links];
 return '<section id="'+anchor+'" class="section wrap" aria-labelledby="'+anchor+'-heading"><p class="eyebrow">OPENRGD ECOSYSTEM</p><h2 id="'+anchor+'-heading">'+esc(row.heading)+'</h2><p class="lead">'+esc(row.lead)+'</p><div class="grid">'+links.map(link=>'<a class="card" href="'+esc(link.url)+'"><h3>'+esc(link.name)+'</h3><p>'+esc(link.context)+'</p><span class="more">Explore resource ↗</span></a>').join('')+'</div><p>These are editorial navigation references. Scientific evidence, governance and publication remain with their respective sources.</p></section>';
}
