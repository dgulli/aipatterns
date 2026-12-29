# Quickstart: What's changing and where to find it

## Summary

This branch updates the technical overview to explain the four platform services shipped in
branches 013–021. If you want to understand what changed:

1. **Start with `00-introduction.md`** — the architecture diagram and "Key platform services"
   section now explain Agent Identity, Agent Registry, Agent Gateway, and Agent Observability
   with a "what / why / gap" structure.

2. **For depth, read `10-platform-services.md`** — the new chapter covers each service in full:
   architecture, integration points, configuration, and links to GCP documentation.

3. **For the security picture, read `08-security.md`** — Agent Gateway now appears as an
   explicit layer in the defence-in-depth model.

## Files changed

| File | Change type | What changed |
|------|------------|-------------|
| `docs/technical-overview/00-introduction.md` | Edit | Architecture diagram updated; "A few things to notice" → "Key platform services" with 4 new sub-sections |
| `docs/technical-overview/08-security.md` | Edit | Defence-in-depth diagram adds Agent Gateway; new Layer 1b narrative; 2 new threat-control rows |
| `docs/technical-overview/10-platform-services.md` | Create | New chapter: full coverage of Agent Identity, Agent Registry, Agent Gateway, Agent Observability |
| `docs/technical-overview/README.md` | Edit | Add row for chapter 10 |
| `docs/022-technical-overview-docs.md` | Create | Branch documentation (required by constitution) |

## Verification steps

1. Open `docs/technical-overview/00-introduction.md` in GitHub Markdown preview — confirm
   the architecture diagram renders and shows Agent Gateway, Agent Registry, and Observability.

2. Read the "Key platform services" section — confirm you can answer "what is Agent Gateway?"
   and "what did Agent Registry replace or enable?" without leaving the introduction.

3. Open `docs/technical-overview/10-platform-services.md` — confirm all four services have
   dedicated sections with Mermaid diagrams.

4. Open `docs/technical-overview/08-security.md` — confirm Agent Gateway appears in the
   defence-in-depth diagram.

5. Run `grep -r "10-platform-services" docs/technical-overview/` — should match
   `00-introduction.md` and `README.md`.
