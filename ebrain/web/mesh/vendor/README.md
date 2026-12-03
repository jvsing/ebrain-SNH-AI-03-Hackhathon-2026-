# Vendored browser library

Served from this repository so the Memory Mesh makes no third-party request at runtime. Approved in ADR-001.

| | |
|---|---|
| Package | `3d-force-graph` |
| Version (pinned) | `1.80.1` (published 29 Sep 2026) |
| Licence | MIT, Copyright (c) 2017 Vasco Asturiano |
| Source | https://registry.npmjs.org/3d-force-graph/-/3d-force-graph-1.80.1.tgz |
| Tarball integrity (registry, verified) | `sha512-8+JcH/K1MkVncxthCVg1vdNY49PSUY7gPMlFzBHJD91AmofqqxZNnVo5RfY61BShwZk6koqyYK7f5hp+NT6utQ==` |
| Obtained | 3 Dec 2026. Two files extracted; nothing from the package was installed or run during download. |

| File here | File in the tarball | Bytes | SHA-256 |
|---|---|---|---|
| `3d-force-graph.min.js` | `package/dist/3d-force-graph.min.js` | 1389954 | `13088340aad408156064fd120c3bc3a47c93a3cc45b8f132d6284b20e2223be9` |
| `LICENSE.3d-force-graph` | `package/LICENSE` | 1072 | `7262e566e874d1ce8cfadace01d4f635f8d704b6bdf7b4345cc028e5faeafded` |

Both files are unmodified. A test compares their hashes with this table.

The minified build also contains the library's own dependencies (three.js revision 186 among them) and
carries no licence comments for them. The licence file above covers `3d-force-graph` only. The other packages are
listed in `THIRD_PARTY_NOTICES.md`; their licence texts are **not yet held here**.

Latest at the time was 1.80.3, six days old; 1.80.1 was chosen for its longer public exposure.

To update: download the new tarball from the official registry into an empty directory outside the
repository, verify the registry integrity value, copy the same two files, update both tables and redo
`THIRD_PARTY_NOTICES.md`.
