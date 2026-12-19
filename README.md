> **SYNC-07C · Technical integration review. Scientific work and publication remain on hold.**
> The public entrypoint retains five routes and four indexable pages in production.
> Use the isolated static check in `scripts/test_research_context.py` for the
> 22-route technical build and 25-page workspace. It requires the retained
> draft objects. Run neither the old renderer nor the nine-job technical
> workflow against the public root. The exact technical README, workflow
> and package 0.1.10 are preserved in the original draft at 95fd368f.
> The historical text below does not establish current deployment status.
> Scientific holds and WORKSPACE-01G remain unchanged.

# worldactionmodel.org — WAM-001A.3 (v0.1.2)

**Original research.** Original research hypotheses, architecture, program and governance. This is a standalone foundation preview, not a released product or deployed service. All inherited scientific records are provisional; source and artifact license re-audit remains pending.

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
