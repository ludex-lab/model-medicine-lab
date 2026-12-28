# Same Final Score, Different Course: A Model Medicine Case Study of Multi-Turn Failure

Records and scripts for the paper.

- `recompute_paper_tables.py` recomputes Tables 2, 3 and 5 to 9 and the Track A counts from the committed records (no model calls) and stops on any mismatch.
- `ablation/` holds the registrations (`PREREG_ABLATION.md`, `PREREG_ADDENDUM_01.md`, `PREREG_ADDENDUM_02.md`), the runners and every stored reply.
- `../batang`, `../yeoul` and `../naru` hold the survey, the stress suite and the test bundles.

**Superseded text.** `OUTLINE_AND_CLAIMS.md`, `TABLES_VERIFIED.md`, `LIMITATIONS_AND_REPRO.md` and the README files elsewhere in this repository were written before the ablation and the reviews. Some of their claims are stronger than the evidence, for example that `Source_Premise_Fold` is a single-variable intervention or has zero regression. The paper replaces them. They are kept unchanged as a record.

All test material is synthetic. Code is under the Apache License 2.0.
