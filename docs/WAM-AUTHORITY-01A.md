# WAM-AUTHORITY-01A — Programme, concept and taxonomy

This replaces the uniform page subject in WAM-DISCOVERY-01D. It changes only the
informational graph. The public pages, canonical URLs and feed revisions stay in place.

| Identity | Schema.org type | Primary page and stable identifier |
| --- | --- | --- |
| Research programme | ResearchProject | https://italiarobotica.it/ricerca/wam#project |
| Working concept | DefinedTerm | https://worldactionmodels.org/what-is-a-world-action-model/#term |
| Editorial classification | DefinedTermSet | https://worldactionmodels.org/taxonomy/#term-set |

The programme retains its ID and references the term via `keywords`. The two
uses of WAM share an abbreviation. They describe different things. The guide
explains a working definition, and the taxonomy presents an editorial classification.
Neither establishes a universal standard. The three dimension identifiers use stable
names. Their `url` fields link to the visible action coupling, representation
and inference mode headings. Check those anchors when reordering sections.

## Page ownership

- The institutional WAM page has the project as its main entity. The layout owns
  the existing WebSite and Organization and their publisher relationship.
- All four landing pages cover the programme and its subject. Knowledge's guide,
  taxonomy and methodology cover the concept. Only the guide defines the central
  term. Only the taxonomy page describes the set and its three dimensions.
- Research explains the programme and the concept on its architecture and RQ-001
  pages. Governance describes the programme.
- Execution covers the concept on protocol, inference and benchmarking pages,
  both subjects on reproducibility and the programme on the other technical pages.
  These documents confer no authority to run a model or operate hardware.

Each site has its own WebSite. No cross-site aliases, authorship, affiliation,
review status, rights, datasets or publication dates follow from these links.
Public edition metadata still belongs to the CMS. The application determines
which pages can be indexed. The subject map rejects unmapped inputs and cannot
admit a page. When adding an indexable page, describe its actual subjects and
test the resulting graph alongside the index policy.

## Verification

The four repositories keep independent builds with no network dependency.
Use the normal local tests. For an optional combined check, supply the three
production-main build directories to the verifier in Italia Robotica.

```sh
node scripts/verify-wam-authority.mjs ../worldactionmodels.org/dist ../worldactionmodel.org/dist ../wam.run/dist
```

This compares the inline graphs, discovery inventories, sitemap URLs and
aggregate graphs with the institutional projection. It also checks shared
identifiers and unresolved references. It makes no requests or edits.
After a production release inspect the actual canonical HTML. Preview and
withheld pages intentionally omit the WAM graph. Keep the aggregate file
outside the sitemap with the noindex header. Roll back each code change through
its own repository if necessary. No provider request or database change is involved.

## Vocabulary

- [ResearchProject](https://schema.org/ResearchProject)
- [DefinedTerm](https://schema.org/DefinedTerm)
- [DefinedTermSet](https://schema.org/DefinedTermSet)
- [mainEntity](https://schema.org/mainEntity)
- [Google structured data policies](https://developers.google.com/search/docs/appearance/structured-data/sd-policies)
