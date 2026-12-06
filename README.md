# worldactionmodel.org — WAM-001B.4C.3 (v0.1.10 candidate)

**Original research.** Original research hypotheses, architecture, program and governance. This is a standalone foundation preview, not a released product or deployed service. All inherited scientific records are provisional; source and artifact license re-audit remains pending.

## Original research

See [research record index](docs/research/RESEARCH-INDEX.md) for RQ-001, H-001/A-001, competing H-002 and P-001. The protocol is a draft preregistration candidate; no study or trained/validated research WAM exists yet. W-001/O-001 define a public-fixture forward world and separately expressed reference oracle; run python3 lab/w001/test_conformance.py. C-001/RA-001 add comparator public-fixture prototypes and engineering resource receipts (see lab/comparators/README.md). DC-001/EI-001 add public fixture custody and Linux isolation checks (lab/custody/README.md; Linux x86-64 Landlock ABI >=3 and system libseccomp required for this lab only). VP-001/RS-001 add development-only capacity/calibration pilot and supervised deadlines (lab/pilot/README.md). P-001 v0.2.0 and H-001 v0.1.1 are proposed documentary successors; FR-001 explicitly blocks freeze. B.4C.1 was design-only; PRD-001 adds a separate development-only remediation lab (lab/remediation/README.md), keeping all earlier source revisions and implementations unchanged. PEU-001 adds an owner-local efficiency/contextual uncertainty lab (lab/efficiency/README.md) with five paired public development seeds. No sealed test dataset, independent review or confirmatory study training. WAM-SYNC-02 reconciled SYNC-01C and authorized a new bounded cycle. IFP-001 (B.4C.4) adds design-only exposure/precision/resource planning (lab/planning/README.md), no new allocation or website change. BTR-001 (B.4C.5) adds exact bounded training and short resident worker engineering feasibility on the same exposed PEU fixture (lab/bounded/README.md); no full-size fit or scientific qualification. TRQ-001 (B.4C.6) adds exact bounded feature reuse, abstract throughput and serial lifecycle accounting (lab/throughput/README.md); WAM-SYNC-03 reconciled the prior cycle; DNK-001 (B.4C.7) adds deterministic local native-kernel feasibility on the same exposed fixture (lab/numerical/README.md), no study or changed shared budget. DFP-001 (B.4C.8) adds exact packed feature access on the same exposed fixture (lab/packed/README.md), no new allocation or scientific decision. SWR-001 (B.4C.9) adds full working-set and conditional whole-budget rehearsal with copies of historical records only (lab/scale_rehearsal/README.md); WAM-SYNC-04 reconciled that cycle. [TMR-001](docs/research/RQ-001/TMR-001-v0.1.0.md) (B.4C.10) is a design-only comparison of prospective training methods and selection schedules, with unchanged scientific criteria and budget. No candidate adopted. [PSQ-001](docs/research/RQ-001/PSQ-001-v0.1.0.md) (B.4C.11) proposes prospective selection and resource qualification procedures, pending independent and central review. [APR-001](docs/research/RQ-001/APR-001-v0.1.0.md) (B.4C.12) reviews prospective family allocation and joint precision readiness without generating data or changing the protocol. SYNC-04 local 3/3 complete; stop pending SYNC-05. The site renders the versioned documents locally; no DB or peer build dependency.

## Build and validate

Requires Node.js 22+ and Python 3.9+ (standard library). No npm dependencies, database, shared workspace or sibling checkout.

```sh
npm test
python -m http.server 8100 --bind 127.0.0.1 --directory dist
```

`dist/` is generated locally. `site.mjs` is locally owned presentation scaffolding derived from A.2, not a shared package or synchronous release constraint. Peer links are intended HTTPS destinations, not build dependencies or a claim that the sites are active.

## Git and Vercel

Repository: `OpenRGD/worldactionmodel.org` (proposed). Team: `equipecreative`. Project: `worldactionmodel`. Root directory: repository root (`.`). Framework: Other. Build command: `npm run build`; output: `dist`. Preview only. CI checks the local site. All pages emit noindex; deployment headers repeat the protection. Noindex is not authentication; use deployment protection for non-public work. No custom domain binding until reviewed release. No cross-domain redirects.

See `docs/ARCHITECTURE.md` for authority and contract boundaries, `docs/LICENSING.md` for publication review, and `site-policy.json` for owned routes. No physical actuation, execution endpoint, secrets or paid infrastructure.

## Local Research Workspace (01A)

See [the offline preview instructions](docs/RESEARCH-WORKSPACE-01A.md). Run `node scripts/preview_research_workspace.mjs` then `node scripts/serve_research_workspace.mjs`, and open http://127.0.0.1:4175/workspace/. Local-only, read-only and noindex; not authenticated protection. Public `dist`, routes and deployment policy remain unchanged. No scientific readiness, allocation or execution authority.

### Workspace 01B

The same local commands open the UX and evidence-navigation candidate. [01B scope and checks](docs/RESEARCH-WORKSPACE-01B.md). Guided historical comparisons, signed common-scale plots, local fragment restoration, document filters and exact evidence return links; no public output or scientific changes.
