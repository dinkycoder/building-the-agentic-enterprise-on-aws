# Building the Agentic Enterprise on AWS

A companion lab guide that rebuilds the exact MREP (Macro Research and Education Platform) described in Jaroslav Pantsjoha's *Building the Agentic Enterprise* (Packt, 2026) on AWS, with Amazon Bedrock models in place of Gemini. Each lab follows one chapter of the book, so every lesson is practiced on the system the book was written around.

The plan for all thirteen labs is in [`docs/plan/lab-plan.pdf`](docs/plan/lab-plan.pdf). Its checklist boxes are clickable in Edge, Chrome, Firefox or Acrobat Reader; download the file rather than ticking in a preview.

## Ground rules

1. The book's decision register (Table 13.1, pp. 700-707) is canonical; each lab is accepted against the register rows it implements.
2. Only the cloud changes. Every AWS substitution that changes a shape is recorded in the plan's divergence register.
3. Anything the book leaves unspecified carries a `# FILL-IN` comment in code or a *Fill-in* label in docs.
4. Book text stays out of git. Prompts and instructions typed from the book go in the gitignored `book-local/` folder; the repo cites chapter and page instead.
5. Smallest faithful footprint: every component is built at its smallest size, and hourly resources are destroyed at the end of each lab session.

## Planned layout

| Path | Holds |
| --- | --- |
| `labs/00-foundations` to `labs/12-assembly` | One folder per lab: instructions, Terraform stack, `up` and `down` targets |
| `agents/<agent>/` | The book's standard agent repository (Ch. 11, p. 564): `src/`, `prompts/`, `tests/unit`, `tests/evals`, `terraform/`, `Dockerfile` |
| `mcp/` | The three tool servers: `sec-filings`, `fred-macro`, `sector-reports` |
| `platform/terraform/modules/` | Organization, data perimeter and Agent Blueprint modules |
| `docs/` | The plan, the register mapping and the operating-model documents |
| `tools/pdf/` | Makes the plan PDF's checklist clickable and click-tests it (`make plan-pdf`, see [`docs/plan/README.md`](docs/plan/README.md)) |
| `book-local/` | Gitignored; your own typed excerpts from the book |

## Status

| Lab | Chapter | State |
| --- | --- | --- |
| Plan | All | Drafted 2026-12-03; Lab 0 rewritten for the live organization |
| 0 | Preface, 1 | Planned; fits the current 10-account limit, with the quota increase to 15 pending |
| 1 to 12 | 2 to 13 | Not started |
