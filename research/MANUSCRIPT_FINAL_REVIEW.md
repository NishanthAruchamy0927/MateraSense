# MaternaSense AI — Manuscript Final Review

## Review scope

This final review assesses `research/IEEE_MANUSCRIPT_REVISED.md` against `research/MANUSCRIPT_EVIDENCE_AUDIT.md`, `research/REFERENCE_VERIFICATION.md`, `experiments/EXPERIMENT_RESULTS.md`, `experiments/EXPERIMENT_PROTOCOL.md`, raw JSON, and the existing figure set. No experiments were rerun, and no release ZIP, source code, dependency, raw result, or figure was modified. All conclusions in this review are evidence-preservation and academic-writing observations.

## Evidence consistency

**Status: acceptable after the corrections already incorporated.**

- Audit integrity: baseline 627/3000 unaudited; patched 0/2373; independently recomputed.
- Receipt-phase failure: baseline 277 extras, 105 unacknowledged, 382 rows without receipts; patched 0/1500 extras and unacknowledged.
- Concurrent delivery: baseline 1024 for 200 operations; 824 extras; patched 200 for 200; independently recomputed.
- Real SIGKILL: baseline 55 kills/17 extras/3200 operations; patched_olddeps 41/0/3200; patched_newdeps 51/0/3200. Separate reporting is preserved.
- Timestamp: 49920 total comparisons; 10920 backend plus 39000 frontend; no mismatch.
- Offline: 10/10 for all listed properties, Wilson [72.2459%,100%].
- Correction history: 750 originals, 0 modified, 300 invalid requests, 0 invalid rows, 500 corrections per configuration in F, 0 dangling targets/FK violations.
- Outbox: zero lost read-backs for 30000 read-back operations across tested volumes; getAll 5.9/54.5/305.7/594.9 ms and drain approximately 216 ops/s.

Remaining evidence-text risk: Table I contains one corrected offline Chromium row, where only patched_newdeps ran Experiment A. The body clearly states this configuration; confirm that no later formatting change reintroduces baseline/patched-old entries.

## Statistical correctness

**Status: generally correct with n and denominator caveats retained.**

- Wilson intervals are correctly described for audit, unacknowledged, and offline proportions.
- Zero-event intervals use 3/n rule-of-three correctly in the audit body and are clearly bounded to observed denominators.
- Real-SIGKILL section reports per-kill rule-of-three separately for 41 and 51 kills rather than pooling incompatible dependency configurations.
- Performance language is mixed and descriptive. It does not claim significance with n=3.
- Timestamp multiplicities are now explicitly decomposed and do not imply 49920 independent observations.
- The body should retain the distinction that injected p=0.2 is a stress parameter, not a natural frequency.
- The 17 baseline excess rows/3200 Wilson interval is a row/operation interval in generated results, not a kill interval. The revised manuscript avoids presenting it as a kill probability.

## Reference completeness

**Status: conditional—publisher metadata mostly complete, but final venue formatting and several records need author/venue decisions.**

- References [1]-[7] and [9] have DOI-backed or publisher-backed metadata and are suitable for a first final bibliography pass.
- Reference [2] now has verified full authors through Crossref and should replace abbreviated author text.
- Reference [4] has the complete 12-author list available and can replace “et al.” if the target IEEE venue requires complete author lists.
- Reference [5] has a complete Crossref author list but contains over 30 authors. Final venue style and et al. rules apply.
- Reference [8] has no DOI and needs final proceedings metadata/page verification.
- Reference [10] has an official USENIX page and no DOI; it is suitable for conference-style citation with venue/location.
- Reference [11] is official technical documentation, not peer-reviewed literature. It should have an access date and stable page URL.
- The prior claim that no retrieved source reported this topic must remain scoped to the limited literature review; it must not become an absence proof.

## Figure and table integrity

**Status: all nine referenced PNGs exist; no broken image path was found.**

Verified files and dimensions:

| Figure | File | Dimensions | Status |
|---|---|---:|---|
| 1 Architecture | fig_architecture.png | 1080x450 | Exists |
| 2 Workflow | fig_workflow.png | 1080x360 | Exists |
| 3 Synchronisation | fig_sync.png | 1080x390 | Exists |
| 4 Audit transaction | fig_audit_txn.png | 1080x390 | Exists |
| 5 Experimental workflow | fig_experiment_flow.png | 1080x285 | Exists |
| 6a Audit integrity | fig_audit_integrity.png | 525x390 | Exists |
| 6b Sync duplicates | fig_sync_duplicates.png | 525x420 | Exists |
| 7a Performance | fig_performance.png | 1080x390 | Exists |
| 7b Outbox volume | fig_outbox_volume.png | 525x390 | Exists |

No filename mismatches or missing image paths were found in either manuscript. Both have caption-style alt text rather than formal IEEE figure captions. Recommended fixes:

1. Convert the “Figures” section to captioned figures with “Fig. X.” labels and short descriptions under each image.
2. Add an in-text callout for every figure, not only the subfigures and architecture sections. The revised manuscript currently has most figures grouped in the final section without explicit calls for Figs. 2-5 and 7b.
3. Add direct table callouts. Table I is in the revised manuscript but should be referenced in Section VI or in the introductory results paragraph.
4. Confirm that figure 7a's bar labels and axes do not imply statistical confidence intervals: the error bars represent repeat ranges or per-repeat spread according to the experiment files and analysis script.
5. Confirm that figure 6a's title/labels use “committed rows without audit” and not “unaudited requests”; the image and data are consistent.

No evidence inconsistency was found in the image contents reviewed. The remaining issue is publication formatting rather than missing or corrupted evidence.

## Ethical and clinical-scope statements

**Status: strong and preserved.**

- Synthetic data and synthetic faults are disclosed throughout.
- No real patient data or protected evidence was used, according to project evidence and release reports.
- The manuscript says the work is not clinically validated and is not a medical device.
- It makes no diagnosis, predictive, outcome, safety, or automated-CTG claim.
- It disclaims conformance with the WHO Labour Care Guide.
- It identifies self-declared actors and no tamper-evident audit.
- It requires ethics approval and data-governance review for future clinician/patient evaluation.

Before submission, author information is still required. Do not fabricate institutional affiliations, ethics approval identifiers, consent status, funding, or conflicts.

## Remaining blockers to submission

1. **Author/affiliation metadata:** complete authors, affiliations, corresponding-author details, funding, conflicts, and author contributions.
2. **Venue selection:** select a venue and apply its page limit, reference style, table/figure placement, and anonymization rules.
3. **Reference finalization:** [5] and [8], plus conference/page details for [10] and access date for [11], require final venue-level checking.
4. **Figure captions and cross-references:** turn grouped images into formal numbered/captioned figures and cross-reference all figures and Table I.
5. **Manuscript title and abstract:** retain the required working title. The abstract is complete but should be shortened if the target venue imposes a hard word limit.
6. **Independent review:** the project reports only same-agent/internal reviews. Independent technical and clinical-domain review remain advisable and are not represented as complete.
7. **Windows/Python 3.11 validation:** not tested in the release evidence. Do not add a Windows or Python 3.11 claim.
8. **Broader limitations:** no real power loss, storage quotas, multi-tab/multi-device, additional browsers, real networks, or production hardware. Keep these prominently in the limitations and conclusion.
9. **No systematic literature review claim:** the existing literature search is explicitly incomplete and should remain so. A novelty or gap claim should not strengthen beyond the review's scope.
10. **Formal ethics:** no human-subject claim should be introduced. If future work was actually approved, obtain the exact approval body and identifier before publication; do not imply approval occurred.

## Overall assessment

The revised manuscript is internally consistent with the extracted evidence and is suitable as a structured author-review draft. It should not yet be submitted without author metadata, venue formatting, final reference confirmation, formal figure captions/cross-references, and independent review. It must continue to characterize this work as a synthetic, engineering, fault-injection case study rather than a clinically validated system.