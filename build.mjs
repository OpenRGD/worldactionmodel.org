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
      "Research standards"
    ]
  ],
  "home": {
    "title": "World Action Model — Predictive action research",
    "desc": "An independent research programme investigating predictive representations, action selection and reproducible evaluation.",
    "eyebrow": "WORLD ACTION MODEL",
    "headline": "Predictive action research",
    "lead": "We study whether predicting the consequences of candidate actions improves decision-making. Our first research question compares an action-conditioned predictive model with a direct sequence selector using matched information.",
    "cta": [
      [
        "/program/",
        "Research programme"
      ],
      [
        "/architecture/",
        "Architecture"
      ]
    ],
    "status": "Research programme · v0.1",
    "boundary": "Not a released model. The first confirmatory study has not started.",
    "diagram": [
      "Observe",
      "Predict",
      "Select"
    ],
    "section": "Research",
    "cards": [
      [
        "/program/",
        "RQ-001",
        "Predictive action selection versus a direct selector."
      ],
      [
        "/architecture/",
        "Architecture",
        "Observation history, predictions and action selection."
      ],
      [
        "/publications/",
        "Publications",
        "Research documents and their review status."
      ]
    ]
  },
  "pages": [
    [
      "/architecture/",
      "Predictive action architecture",
      "Our proposed architecture separates the information available to a decision-maker, the prediction of possible outcomes and the selection of an action sequence.",
      "ARCHITECTURE",
      "Predictive action architecture",
      "Our proposed architecture separates the information available to a decision-maker, the prediction of possible outcomes and the selection of an action sequence.",
      [
        [
          "Observation",
          "A decision starts from a history of observations and a goal. The predictive model and its direct comparator should receive the same information."
        ],
        [
          "Action-conditioned prediction",
          "For each candidate action sequence, the model represents possible future states and uncertainty. Evaluation must distinguish useful predictions from confident but inaccurate ones."
        ],
        [
          "Decision-making",
          "An action selector scores candidate sequences against the objective and relevant constraints. A direct selector can estimate these scores without an explicit future-state representation; its performance is the comparison of interest."
        ],
        [
          "Execution boundary",
          "The research output is a proposed action, not permission to control a robot. Execution and physical safety require separate authorization."
        ]
      ],
      "/program/",
      "RQ-001"
    ],
    [
      "/program/",
      "RQ-001: predictive action versus direct selection",
      "Does explicit prediction of future states improve bounded decision-making compared with a strong direct sequence selector?",
      "RESEARCH QUESTION",
      "RQ-001: predictive action versus direct selection",
      "Does explicit prediction of future states improve bounded decision-making compared with a strong direct sequence selector?",
      [
        [
          "Study design",
          "The proposed comparison uses matched observations, comparable opportunities to select configurations, family-disjoint evaluation and paired measurements. The intended endpoint is decision utility on shifted test conditions, with collision risk and resource use considered separately."
        ],
        [
          "Competing explanations",
          "A direct selector may perform just as well without generating an explicit future representation. The comparison must account for model capacity, training exposure and selection opportunity rather than attribute every performance difference to architecture."
        ],
        [
          "Current state",
          "The protocol is under methodological review. It has not been frozen or registered, and no confirmatory study has started."
        ],
        [
          "Reporting",
          "Results will need to include uncertainty, failures and the experimental conditions under which they were obtained. A negative or inconclusive result remains an informative outcome."
        ]
      ],
      "/publications/",
      "Publications"
    ],
    [
      "/publications/",
      "Publications",
      "Research manuscripts will appear here with their authors, version, sources and review status.",
      "RESEARCH",
      "Publications",
      "Research manuscripts will appear here with their authors, version, sources and review status.",
      [
        [
          "Availability",
          "No research manuscripts have been published on this site yet."
        ],
        [
          "Review",
          "An article marked open for review has not necessarily undergone independent scientific review."
        ],
        [
          "Corrections",
          "Substantive corrections will be associated with an identifiable edition."
        ]
      ],
      "/governance/",
      "Research standards"
    ],
    [
      "/governance/",
      "Research standards",
      "The project distinguishes scientific hypotheses from empirical evidence, and editorial review from independent replication.",
      "GOVERNANCE",
      "Research standards",
      "The project distinguishes scientific hypotheses from empirical evidence, and editorial review from independent replication.",
      [
        [
          "Scientific claims",
          "State the conditions under which a claim could be supported or contradicted. Missing or invalid observations are not evidence that the hypothesis is false."
        ],
        [
          "Independent review",
          "A review of our own work does not establish independence. Relevant expertise, conflicts of interest and the reviewed version must be identified."
        ],
        [
          "Provenance",
          "Report the sources, methods, artifact versions and limitations behind each observation. Distinguish reported results from independently reproduced observations."
        ],
        [
          "Project scope",
          "Research addresses hypotheses and methods; the Knowledge platform catalogues scientific information; the Execution platform describes reproducibility and run evidence."
        ]
      ],
      "/program/",
      "RQ-001"
    ]
  ]
};
const {page,finish}=site({key:config.key,dir:import.meta.url,nav:config.nav});
const a=(href,label,cls='')=>'<a'+(cls?' class="'+cls+'"':'')+' href="'+esc(href)+'">'+esc(label)+'</a>';
const h=config.home;
const diagram='<div class="diagram" aria-label="Conceptual three-step research framework"><p class="diagram-caption">Conceptual illustration</p><svg aria-hidden="true" viewBox="0 0 320 142" fill="none"><path d="M40 104 117 44 203 89 280 25" stroke="#7086a5" stroke-dasharray="4 5" stroke-width="2"/><path d="M40 104 117 44 203 89M117 44 203 25 280 25M117 44 203 124 280 80" stroke="var(--signal)" stroke-width="2" stroke-linecap="round" opacity=".8"/><circle cx="40" cy="104" r="14" fill="#17283f" stroke="var(--signal)" stroke-width="3"/><circle cx="117" cy="44" r="18" fill="#17283f" stroke="var(--signal)" stroke-width="3"/><circle cx="203" cy="89" r="15" fill="#17283f" stroke="var(--signal)" stroke-width="3"/><circle cx="203" cy="25" r="6" fill="var(--signal)"/><circle cx="203" cy="124" r="6" fill="var(--signal)"/><circle cx="280" cy="25" r="7" fill="var(--signal)"/><circle cx="280" cy="80" r="7" fill="var(--signal)"/></svg><ol>'+h.diagram.map((label,i)=>'<li>0'+(i+1)+'<strong>'+esc(label)+'</strong></li>').join('')+'</ol></div>';
const home='<section class="hero"><div class="wrap hero-grid"><div><p class="eyebrow">'+esc(h.eyebrow)+'</p><h1>'+esc(h.headline)+'</h1><p class="lead">'+esc(h.lead)+'</p><div class="actions">'+h.cta.map(([href,label],i)=>a(href,label,i?'button secondary':'button')).join('')+'</div></div>'+diagram+'</div></section><div class="status"><div class="wrap"><strong>'+esc(h.status)+'</strong><p>'+esc(h.boundary)+'</p></div></div><section class="section wrap"><h2>'+esc(h.section)+'</h2><div class="grid">'+h.cards.map(([href,title,desc],i)=>'<a class="card" href="'+esc(href)+'"><span class="index">0'+(i+1)+'</span><h3>'+esc(title)+'</h3><p>'+esc(desc)+'</p><span class="more">View page →</span></a>').join('')+'</div></section>';
page('/',h.title,h.desc,home);
for(const [path,title,desc,eyebrow,heading,lead,sections,next,nextLabel] of config.pages){
 const body='<div class="content-head"><div class="wrap"><p class="eyebrow">'+esc(eyebrow)+'</p><h1>'+esc(heading)+'</h1><p class="lead">'+esc(lead)+'</p></div></div><div class="wrap article-layout"><article class="article-body">'+sections.map(([t,p],i)=>'<section id="section-'+(i+1)+'"><h2>'+esc(t)+'</h2><p>'+esc(p)+'</p></section>').join('')+'</article><aside class="aside"><h2>On this page</h2><ul>'+sections.map(([t],i)=>'<li>'+a('#section-'+(i+1),t)+'</li>').join('')+'</ul><h2>Continue exploring</h2><p>'+a(next,nextLabel)+'</p><p>'+a('/','Return to overview')+'</p><p>Edition v0.1</p></aside></div>';
 page(path,title,desc,body);
}
finish();
