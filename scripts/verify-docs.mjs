// Validate local documentation references in a fresh checkout, including
// exact filename casing on case-insensitive development machines.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('../', import.meta.url))
const problems = []
let pages = 0,
  count = 0
function check(filename) {
  const body = readFileSync(filename, 'utf8')
  pages++
  for (const [, link] of body.matchAll(/\]\(([^()\s]+)\)/g)) {
    if (/^(?:https?:|mailto:|#)/i.test(link)) continue
    const name = path.resolve(path.dirname(filename), decodeURIComponent(link.split(/[?#]/)[0]))
    count++
    let actual = root
    try {
      const pieces = path.relative(root, name).split(path.sep)
      if (pieces[0] === '..') throw new Error()
      for (const part of pieces) {
        if (!readdirSync(actual).includes(part)) throw new Error()
        actual = path.join(actual, part)
      }
    } catch {
      problems.push(path.relative(root, filename) + ' → ' + link)
    }
  }
}
function walk(dir) {
  for (const entry of readdirSync(dir)) {
    if (
      ['raw', 'equipment', 'tracks-cache', '_work', '__pycache__', 'node_modules', '.work'].includes(
        entry,
      )
    )
      continue
    const f = path.join(dir, entry)
    if (entry.endsWith('.md')) check(f)
    else if (statSync(f).isDirectory()) walk(f)
  }
}
for (const name of readdirSync(root)) if (name.endsWith('.md')) check(path.join(root, name))
for (const folder of ['docs', 'data', 'scripts']) walk(path.join(root, folder))
assert.equal(problems.length, 0, 'Broken local documentation links\n' + problems.join('\n'))

// The two READMEs are full translations. Compare navigation, illustrations, and
// commands by section so a missing translation can be caught without rendering HTML.
function guide(name, alternate, lang) {
  const body = readFileSync(path.join(root, name), 'utf8').trim()
  const lines = body.split(/\r?\n/)
  for (const line of [lines[0], lines.at(-1)]) {
    assert(line.includes('](' + alternate + ')'), name + ' needs a language switch at both ends')
  }
  return body.split(/^## /m).map((section) => {
    const links = Array.from(section.matchAll(/\]\(([^()\s]+)\)/g), ([, link]) => {
      if (link.startsWith('docs/images/')) {
        assert.equal(link.endsWith('-en.png'), lang === 'en', 'Check screenshot language ' + link)
      }
      if (link.startsWith('https://henry200803.github.io/aviation-route-map/')) {
        assert.equal(new URL(link).searchParams.get('lang'), lang, 'Check map language ' + link)
      }
      return link
        .replace(alternate, 'other-language')
        .replace('?lang=en', '?lang=zh')
        .replace(/-en\.png$/, '.png')
        .replace(/#english$/, '')
    })
    return {
      links: links.sort(),
      commands: section.match(/\bnpm (?:run [\w:-]+|ci|test)\b/g)?.sort() ?? [],
      bullets: section.match(/^- /gm)?.length ?? 0,
      tableRows: section.match(/^\| /gm)?.length ?? 0,
    }
  })
}
assert.deepEqual(
  guide('README.md', 'README.en.md', 'zh'),
  guide('README.en.md', 'README.md', 'en'),
  'README sections, links, examples and commands must match across languages',
)
console.log(pages + ' documents · ' + count + ' local links checked')
