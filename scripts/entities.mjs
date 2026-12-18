// WAM-AUTHORITY-01A. Local projection of the public, informational inventory.
const sites = {
  research: { origin: 'https://worldactionmodel.org', name: 'World Action Model', language: 'en' },
  knowledge: { origin: 'https://worldactionmodels.org', name: 'World Action Models', language: 'en' },
  run: { origin: 'https://wam.run', name: 'wam.run', language: 'en' },
  institutional: { origin: 'https://italiarobotica.it', name: 'Italia Robotica', language: 'it-IT' }
}

const projectUrl = sites.institutional.origin + '/ricerca/wam'
const guideUrl = sites.knowledge.origin + '/what-is-a-world-action-model/'
const taxonomyUrl = sites.knowledge.origin + '/taxonomy/'
export const projectId = projectUrl + '#project'
export const conceptId = guideUrl + '#term'
const taxonomyId = taxonomyUrl + '#term-set'
const ref = id => ({ '@id': id })

export function wamProject() {
  const landings = [sites.research, sites.knowledge, sites.run].map(site => site.origin + '/')
  return {
    '@id': projectId, '@type': 'ResearchProject', name: 'World Action Models',
    alternateName: 'WAM', url: projectUrl, keywords: ref(conceptId),
    subjectOf: [...landings, projectUrl].map(url => ref(url + '#webpage'))
  }
}

function wamConcept() {
  return {
    '@id': conceptId, '@type': 'DefinedTerm', name: 'World Action Model',
    alternateName: 'WAM', url: guideUrl, mainEntityOfPage: ref(guideUrl + '#webpage')
  }
}

// Only the taxonomy page describes this set. Term IDs survive section reordering.
function architectureTaxonomy() {
  const dimensions = [
    ['action-coupling', 'Action coupling', 'section-2'],
    ['representation', 'Representation', 'section-3'],
    ['inference-mode', 'Inference mode', 'section-4']
  ]
  return {
    '@id': taxonomyId, '@type': 'DefinedTermSet', name: 'World Action Model taxonomy',
    url: taxonomyUrl, inLanguage: 'en', about: ref(conceptId),
    hasDefinedTerm: dimensions.map(([slug, name, anchor]) => ({
      '@id': taxonomyUrl + '#term-' + slug, '@type': 'DefinedTerm', name,
      url: taxonomyUrl + '#' + anchor, inDefinedTermSet: ref(taxonomyId)
    }))
  }
}

// Site policy controls admission upstream. Here each published route has an
// explicit subject, so a new route cannot silently inherit a scientific claim.
const concept = [conceptId]
const programme = [projectId]
const both = [projectId, conceptId]
const subjects = {
  institutional: { '/ricerca/wam': both },
  knowledge: {
    '/': both, '/what-is-a-world-action-model/': concept,
    '/taxonomy/': concept, '/methodology/': concept
  },
  research: {
    '/': both, '/architecture/': both, '/program/': both, '/governance/': programme
  },
  run: {
    '/': both, '/protocol/': concept, '/architecture/': programme,
    '/inference/': concept, '/environments/': programme, '/resources/': programme,
    '/benchmarking/': concept, '/nodes/': programme, '/reproducibility/': both,
    '/safety/': programme
  }
}

export function entityGraph(role, documents) {
  if (!Object.hasOwn(sites, role) || !Array.isArray(documents) || !documents.length) {
    throw Error('Invalid public entity inventory')
  }
  const site = sites[role]
  const websiteId = site.origin + '/#website'
  const graph = [wamProject(), wamConcept()]
  // Italia Robotica already supplies the WebSite and its publisher in the layout.
  if (role !== 'institutional') {
    graph.push({
      '@id': websiteId, '@type': 'WebSite', url: site.origin + '/',
      name: site.name, inLanguage: site.language,
      about: ref(role === 'research' ? projectId : conceptId)
    })
  }
  const seen = new Set()
  for (const { url, title, description } of documents) {
    const { pathname } = new URL(url)
    if (url !== site.origin + pathname || !Object.hasOwn(subjects[role], pathname) ||
        seen.has(url) || typeof title !== 'string' || !title.trim() ||
        typeof description !== 'string' || !description.trim()) {
      throw Error('Invalid public entity page')
    }
    seen.add(url)
    const page = {
      '@id': url + '#webpage', '@type': 'WebPage', url, name: title, description,
      inLanguage: site.language, isPartOf: ref(websiteId),
      about: subjects[role][pathname].map(ref)
    }
    if (url === projectUrl) page.mainEntity = ref(projectId)
    if (url === guideUrl) page.mainEntity = ref(conceptId)
    if (url === taxonomyUrl) {
      graph.push(architectureTaxonomy())
      page.mainEntity = ref(taxonomyId)
    }
    graph.push(page)
  }
  return { '@context': 'https://schema.org', '@graph': graph }
}

// JSON-LD is inert data. Escape HTML-breaking characters.
export function safeJsonLd(graph) {
  return JSON.stringify(graph).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029')
}
