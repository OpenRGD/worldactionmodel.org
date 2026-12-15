import {site,esc} from './site.mjs';
const config = {
  "key": "research",
  "nav": [
    [
      "/architecture/",
      "Architecture"
    ],
    [
      "/program/",
      "Research"
    ],
    [
      "/publications/",
      "Publications"
    ],
    [
      "/governance/",
      "Governance"
    ]
  ],
  "home": {
    "title": "World Action Model research",
    "desc": "An independent research programme investigating predictive representations, action selection and reproducible evaluation.",
    "eyebrow": "01 / CREATE",
    "headline": "Can intelligence act better by predicting?",
    "lead": "We investigate whether explicit representations of possible futures improve decisions. Our research starts with falsifiable questions, strong comparisons and transparent evidence.",
    "cta": [
      [
        "/program/",
        "Explore the research"
      ],
      [
        "/architecture/",
        "Understand the architecture"
      ]
    ],
    "status": "Research proposal · v0.1",
    "boundary": "Not a released model. No trained WAM, confirmed advantage or physical robot capability is claimed.",
    "diagram": [
      "Observe",
      "Predict",
      "Select"
    ],
    "section": "Research with a testable purpose",
    "cards": [
      [
        "/program/",
        "Research programme",
        "RQ-001 examines predictive action selection against a competitive direct alternative."
      ],
      [
        "/architecture/",
        "Architecture",
        "Explore observation, action-conditioned future representations, selection and authority boundaries."
      ],
      [
        "/publications/",
        "Publications & review",
        "A versioned reading room for manuscripts admitted through the editorial process."
      ]
    ]
  },
  "pages": [
    [
      "/architecture/",
      "Predictive action architecture",
      "A proposed architecture separating observation, prediction, action selection and authorization.",
      "Architecture / proposal",
      "From observation to possible futures.",
      "We study prediction as a component of decision-making, not as permission to operate a physical system.",
      [
        [
          "Observation",
          "A decision begins with an explicit observation history. Uncertainty, incomplete information and source provenance must remain visible."
        ],
        [
          "Prediction",
          "Candidate actions condition possible future outcomes. A representation may be structured or learned; its useful information and calibration must be tested."
        ],
        [
          "Selection",
          "Compare candidate sequences against a declared objective, resource limits and safety constraints. A direct selector is a genuine competing approach."
        ],
        [
          "Authorization",
          "A prediction or selected sequence is only a proposal. External execution and independent safety checks belong to a separate authority boundary."
        ]
      ],
      "/program/",
      "Read the research question"
    ],
    [
      "/program/",
      "Research programme",
      "The scientific question, comparison principles and current experimental readiness for WAM research.",
      "Research / RQ-001",
      "Evidence before capability.",
      "RQ-001 asks whether explicit future representations offer a practically meaningful decision advantage over a strong direct selector.",
      [
        [
          "Question",
          "Does a predictive representation improve decision quality when both approaches receive comparable information and search opportunity? A negative or inconclusive result is scientifically useful."
        ],
        [
          "Method",
          "The proposed comparison uses matched observations, family-disjoint evaluation, paired analysis and prespecified resource constraints. Methodology and comparator adequacy remain under review."
        ],
        [
          "Status",
          "The scientific protocol is not frozen, registered or started. Historical engineering fixtures do not establish a confirmatory result."
        ],
        [
          "Next evidence",
          "Independent methodological, statistical and custody review precedes any separately authorized experiment. We retain failures and report limitations."
        ]
      ],
      "/publications/",
      "Publication and review policy"
    ],
    [
      "/publications/",
      "Research publications",
      "Versioned publication policy and independent review status for World Action Model research.",
      "Publications / v0.1",
      "A record that can be challenged.",
      "Research publications should identify their exact version, authorship, sources, assumptions, claims and review status.",
      [
        [
          "Publication status",
          "No manuscript has been admitted to this candidate public surface. Approved articles will be delivered through the shared editorial CMS, rather than duplicated in this site."
        ],
        [
          "Open review",
          "The planned review workflow will distinguish public criticism from accountable independent review. An open-for-review manuscript is not independently peer-reviewed by default."
        ],
        [
          "Corrections",
          "A correction should identify the affected edition and preserve historical meaning. A publication is not an authorization to conduct experiments or execute actions."
        ]
      ],
      "/governance/",
      "Read governance principles"
    ],
    [
      "/governance/",
      "Research governance",
      "Principles for scientific transparency, reproducibility, independent criticism and bounded execution.",
      "Governance",
      "Make the boundaries explicit.",
      "The research programme separates proposals, observations, conclusions and authority. Each has a different evidentiary burden.",
      [
        [
          "Falsifiability",
          "Specify what would support, contradict or leave a claim unresolved. Do not equate missing evidence with a scientific refutation."
        ],
        [
          "Independence",
          "A favourable internal review is not an independent review. Competence, scope and conflicts of interest require separate assessment."
        ],
        [
          "Provenance",
          "Identify exact versions and distinguish author-reported claims from independently reproduced observations."
        ],
        [
          "Scope",
          "World Action Model research, the Knowledge reference and the Execution lab have different responsibilities. A cross-link is not an endorsement or operational grant."
        ]
      ],
      "/program/",
      "Explore the research programme"
    ]
  ]
};
const {page,finish}=site({key:config.key,dir:import.meta.url,nav:config.nav});
const a=(href,label,cls='')=>'<a'+(cls?' class="'+cls+'"':'')+' href="'+esc(href)+'">'+esc(label)+'</a>';
const h=config.home;
const diagram='<div class="diagram" aria-label="Conceptual three-step research framework"><p class="diagram-caption">Conceptual flow · not an execution trace</p><svg aria-hidden="true" viewBox="0 0 320 142" fill="none"><path d="M40 104 117 44 203 89 280 25" stroke="#7086a5" stroke-dasharray="4 5" stroke-width="2"/><path d="M40 104 117 44 203 89M117 44 203 25 280 25M117 44 203 124 280 80" stroke="var(--signal)" stroke-width="2" stroke-linecap="round" opacity=".8"/><circle cx="40" cy="104" r="14" fill="#17283f" stroke="var(--signal)" stroke-width="3"/><circle cx="117" cy="44" r="18" fill="#17283f" stroke="var(--signal)" stroke-width="3"/><circle cx="203" cy="89" r="15" fill="#17283f" stroke="var(--signal)" stroke-width="3"/><circle cx="203" cy="25" r="6" fill="var(--signal)"/><circle cx="203" cy="124" r="6" fill="var(--signal)"/><circle cx="280" cy="25" r="7" fill="var(--signal)"/><circle cx="280" cy="80" r="7" fill="var(--signal)"/></svg><ol>'+h.diagram.map((label,i)=>'<li>0'+(i+1)+'<strong>'+esc(label)+'</strong></li>').join('')+'</ol></div>';
const home='<section class="hero"><div class="wrap hero-grid"><div><p class="eyebrow">'+esc(h.eyebrow)+'</p><h1>'+esc(h.headline)+'</h1><p class="lead">'+esc(h.lead)+'</p><div class="actions">'+h.cta.map(([href,label],i)=>a(href,label,i?'button secondary':'button')).join('')+'</div></div>'+diagram+'</div></section><div class="status"><div class="wrap"><strong>'+esc(h.status)+'</strong><p>'+esc(h.boundary)+'</p></div></div><section class="section wrap"><p class="eyebrow">Explore / 01</p><h2>'+esc(h.section)+'</h2><div class="grid">'+h.cards.map(([href,title,desc],i)=>'<a class="card" href="'+esc(href)+'"><span class="index">0'+(i+1)+'</span><h3>'+esc(title)+'</h3><p>'+esc(desc)+'</p><span class="more">Read more →</span></a>').join('')+'</div></section>';
page('/',h.title,h.desc,home);
for(const [path,title,desc,eyebrow,heading,lead,sections,next,nextLabel] of config.pages){
 const body='<div class="content-head"><div class="wrap"><p class="eyebrow">'+esc(eyebrow)+'</p><h1>'+esc(heading)+'</h1><p class="lead">'+esc(lead)+'</p></div></div><div class="wrap article-layout"><article class="article-body">'+sections.map(([t,p],i)=>'<section id="section-'+(i+1)+'"><h2>'+esc(t)+'</h2><p>'+esc(p)+'</p></section>').join('')+'</article><aside class="aside"><h2>On this page</h2><ul>'+sections.map(([t],i)=>'<li>'+a('#section-'+(i+1),t)+'</li>').join('')+'</ul><h2>Continue exploring</h2><p>'+a(next,nextLabel)+'</p><p>'+a('/','Return to overview')+'</p><p>Version v0.1 · candidate information only.</p></aside></div>';
 page(path,title,desc,body);
}
finish();
