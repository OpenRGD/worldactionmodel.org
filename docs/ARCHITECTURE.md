# Independent repository charter

Role: Original research. Canonical host: `https://worldactionmodel.org`.

Owns original research hypotheses and publications. No canonical registry, model schema or run evidence. No trained model is claimed. Links to the registry and execution laboratory by HTTPS only.

## Ecosystem boundaries

WorldActionModel.org owns original research; WorldActionModels.org owns general definitions, taxonomy and model records; wam.run owns execution documentation and run evidence. OpenRGD owns robot interfaces and actuation authority, Chronograf owns cognitive research, Italia Robotica owns physical embodiment. No implicit endorsement, authority transfer or runtime dependency.

## Lifecycle

Independent CI, build, deployment, tags and rollback. Other domains may be offline without blocking this site's build. The local presentation scaffold may evolve independently. Any future common library must be separately released, explicitly pinned and replaceable. Do not copy domain logic or source data across repositories. A future CMS integration must consume a publication-scoped contract; no shared filesystem or coupled deployment.

The ModelRef/RunEvidence contracts remain drafts, not an accepted ABI. No authorization follows from a model record or research claim. Indexing is controlled by each site's explicit route policy. Research currently permits only the four informational routes in site-policy.json to be indexed on canonical production-main builds; the empty publications route and all previews remain noindex. Public programme summaries do not grant publication, source admission, scientific approval or operational authority.

## Isolated Research records and workspace

The historical RQ-001 renderer, route policy and validators remain an exact technical context, separate from the public build. The technical record archive and local workspace are not publication admission; neither may supply public dist, catalogue receipts, discovery or feeds. Preserve the historical role boundaries for Reality Ingress (original observations and provenance), Cognition (cognitive proposals), Memory (consolidation and retrieval), Chronograf Spec (temporal representation and uncertainty) and Chronograf Research (mathematics and methodology) as optional interoperability context, not mandatory WAM runtime dependencies. The local research index separates question, hypothesis, architecture, protocol, evidence, conclusions and review. R0 remains a candidate; an offline preregistration draft is not a registered study. Future documentary store integration requires shared owner acceptance. See [research index](research/RESEARCH-INDEX.md).
