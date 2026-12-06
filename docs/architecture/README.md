# Architecture

One process serves the website (Streamlit), sign-in, the installer downloads and the HTTP API (FastAPI). The
memory engine is a Python library inside it. Coding agents reach it through a local MCP server on the user's
computer. Sign-in is GitHub through Supabase Auth; data is in Supabase PostgreSQL with row-level security.

| Read | For |
|---|---|
| [diagrams/](diagrams/README.md) | Editable high-level and low-level diagrams (C4 and UML, Mermaid), the ones shown in the README |
| [01-master-architecture.md](01-master-architecture.md) | Containers, stack choices and their costs |
| [02-memory-intelligence.md](02-memory-intelligence.md) | Conflicts, trust, confidence, time, self-healing |
| [03-data-architecture.md](03-data-architecture.md) | Tables and what each answers |
| [04-runtime-sequences.md](04-runtime-sequences.md) | Write and read paths, failure behaviour |
| [05-deployment-security.md](05-deployment-security.md) | Deployment, security layers, measured checks |
| [ebrain_architecture.pptx](ebrain_architecture.pptx) | One-slide summary |
| [architecture_evidence.md](architecture_evidence.md) | Dated evidence behind the slide |
