# Third-party notices: vendored 3d-force-graph build

`3d-force-graph.min.js` bundles other packages and carries no licence comments for them.

**Status: incomplete.** The full licence text and copyright notice is held here only for `3d-force-graph` itself
(`LICENSE.3d-force-graph`). For the 34 packages below, neither the files in this repository nor the
registry.npmjs.org metadata contain a licence text, so **none is reproduced and none has been reconstructed**.
The licence names are what each package declares in its metadata. They are not a substitute for the notices that
these licences require to travel with the code.

## Licence text held

| Package | Version | Licence | Copyright | Text |
|---|---|---|---|---|
| `3d-force-graph` | 1.80.1 | MIT | Copyright (c) 2017 Vasco Asturiano | `LICENSE.3d-force-graph` |

## Licence text not established

How this list was made (3 Dec 2026): the runtime `dependencies` of `3d-force-graph@1.80.1` were followed through
registry.npmjs.org metadata, taking for each range the highest release published no later than that version
(2026-09-29). Type-only `@types/` packages and peer dependencies that nothing in the tree requires are
left out. The publisher's build may have used other versions, and may include only part of a package or none of it.
The one version checked against the build is `three`: the file contains revision 186.

"Author" is the metadata's author field. It is **not** a copyright notice.

| Package | Resolved version | Declared licence | Author (metadata) | Licence text |
|---|---|---|---|---|
| `@babel/runtime` | 7.29.7 | MIT | The Babel Team | Not established |
| `@tweenjs/tween.js` | 25.0.0 | MIT | tween.js contributors | Not established |
| `accessor-fn` | 1.5.3 | MIT | Vasco Asturiano | Not established |
| `d3-array` | 3.2.4 | ISC | Mike Bostock | Not established |
| `d3-binarytree` | 1.0.2 | MIT | Vasco Asturiano | Not established |
| `d3-color` | 3.1.0 | ISC | Mike Bostock | Not established |
| `d3-dispatch` | 3.0.1 | ISC | Mike Bostock | Not established |
| `d3-force-3d` | 3.0.6 | MIT | Vasco Asturiano | Not established |
| `d3-format` | 3.1.2 | ISC | Mike Bostock | Not established |
| `d3-interpolate` | 3.0.1 | ISC | Mike Bostock | Not established |
| `d3-octree` | 1.1.0 | MIT | Vasco Asturiano | Not established |
| `d3-quadtree` | 3.0.1 | ISC | Mike Bostock | Not established |
| `d3-scale` | 4.0.2 | ISC | Mike Bostock | Not established |
| `d3-scale-chromatic` | 3.1.0 | ISC | Mike Bostock | Not established |
| `d3-selection` | 3.0.0 | ISC | Mike Bostock | Not established |
| `d3-time` | 3.1.0 | ISC | Mike Bostock | Not established |
| `d3-time-format` | 4.1.0 | ISC | Mike Bostock | Not established |
| `d3-timer` | 3.0.1 | ISC | Mike Bostock | Not established |
| `data-bind-mapper` | 1.0.3 | MIT | Vasco Asturiano | Not established |
| `float-tooltip` | 1.7.5 | MIT | Vasco Asturiano | Not established |
| `internmap` | 2.0.3 | ISC | Mike Bostock | Not established |
| `kapsule` | 1.16.3 | MIT | Vasco Asturiano | Not established |
| `lodash-es` | 4.18.1 | MIT | John-David Dalton | Not established |
| `ngraph.events` | 1.4.0 | BSD-3-Clause | Andrei Kashcha | Not established |
| `ngraph.forcelayout` | 3.3.1 | BSD-3-Clause | Andrei Kashcha | Not established |
| `ngraph.graph` | 20.1.2 | BSD-3-Clause | Andrei Kashcha | Not established |
| `ngraph.merge` | 1.0.0 | MIT | Andrei Kashcha | Not established |
| `ngraph.random` | 1.2.0 | BSD-3-Clause | Andrei Kashcha | Not established |
| `polished` | 4.3.1 | MIT | Brian Hough | Not established |
| `preact` | 10.29.8 | MIT | not given | Not established |
| `three` | 0.186.1 | MIT | mrdoob | Not established |
| `three-forcegraph` | 1.43.5 | MIT | Vasco Asturiano | Not established |
| `three-render-objects` | 1.43.0 | MIT | Vasco Asturiano | Not established |
| `tinycolor2` | 1.6.0 | MIT | Brian Grinstead | Not established |

## Not identified

The build also holds code that a build tool emits, such as the style-injection helper at the start of the file.
Which packages such helpers come from, their versions and their licences were not established.

## To close the gap

Fetch each listed tarball from registry.npmjs.org into an empty directory outside the repository, verify its
registry integrity value, and copy its licence file's text into this document, without installing or running
anything. Versions should be confirmed against the unminified build or source map of `3d-force-graph@1.80.1`.
