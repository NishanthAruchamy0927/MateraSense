# Literature / Competing-Approach Comparison Matrix

"Not reported" means **I did not find it in the pages I retrieved**; it does not mean the system lacks the feature. Evidence strength reflects the retrieved source type.

## Five closest competing approaches (labour-monitoring tools)
| Approach (source) | Platform / scope | Decision support | Offline / sync design reported | Audit / provenance reported | Evaluation reported | Evidence for outcomes |
|---|---|---|---|---|---|---|
| **ePartogram**, Jhpiego [4] | Android tablet; registers clients, graphs data, stores client files in the app | Auditory reminders; visual alerts from WHO-derived + clinician rules | Not reported in retrieved text (stores files in the app; 3G availability was a site criterion) | Not reported | Mixed methods, 3 sites, 23 SBAs, 103 women | None (quality of care *not measured*) |
| **mLabour** (Schweers et al. 2016; Dimagi/FHI 360 reports) | Mobile app (CommCare-based per vendor blog) with labour-ward workflows | Decision support, automatic prompts | Not reported in retrieved text | Not reported | Prototype: 12 nurses, 1 month; 104 births (grey literature); +18% protocol adherence (vendor blog, self-reported) | No peer-reviewed outcome data retrieved |
| **DAKSH** (IMSEAR pilot record) | Tablet app, 5 primary health centres, India | Alerts, auditory reminders, remote dashboard | Not reported | Not reported | 424/463 births recorded in app | None |
| **WHO Labour Care Guide** [5] | Paper-based "next-generation" partograph | Explicit threshold values to trigger action | n/a (paper) | n/a | 136 practitioners, 1,226 women, 12 facilities, 6 countries | Usability/feasibility only |
| **Computerized tools surveyed** [3] (PartoPen, QUALMAT eCDSS, SELMA, ...) | PCs, digital pen, decision-support systems | Varies | Not analysed in the review | Not analysed | 14 papers; 3 post-implementation evaluations of 2 tools | "No documentation on clinical outcome studies" |
| **MaternaSense AI (this work)** | React/TS PWA + FastAPI + SQLite | Demonstration alert rules, descriptive research assessment with rule traces (no prediction) | **Yes** (IndexedDB outbox, idempotent receipts; fail-closed storage) - measured in Exp. A, B/I, C, H | **Yes** (transactional audit with operation ids; self-declared actors; not tamper-evident) - measured in Exp. D | Synthetic-data system experiments only | **None; not clinically validated** |

## Related technical literature
| Work | Contribution | Overlap with this project | What it does not give |
|---|---|---|---|
| Kleppmann et al. 2019 [7] | Local-first ideals, CRDT discussion | Offline-first principle | No clinical setting, no crash/audit analysis |
| Helland 2007 [8] | Idempotent processing by remembering processed operations; uncertainty in application semantics | The receipt mechanism *is* this pattern | No measurement in a health system |
| Shapiro et al. 2011 [9] | CRDTs / strong eventual consistency | Alternative conflict policy | Not applied here; clinical state transitions are server-arbitrated |
| Crosby and Wallach 2009 [10] | Tamper-evident history tree | Audit logging goal | This project has no tamper evidence |
| Rule et al. 2020 [6] | EHR audit-log research review | Audit logs are standard/mandated | Concerns audit logs as research data, not transactional guarantees |
| Open Health Stack guideline | Offline/sync UX guidance | Sync-status, manual sync, timestamps | Practitioner guidance, no evaluation |

## Feature-level view (what is established vs what this work adds)
| Element | Established in literature? | Status in this project |
|---|---|---|
| Digital partograph / labour monitoring apps | Yes [2][3][4] | Re-implemented (prototype), not novel |
| Offline-first principle | Yes [7] | Implemented and measured |
| Idempotent retry with processed-operation memory | Yes [8] | Implemented; crash window found and closed in the *specific* code base |
| Atomic mutation + receipt + audit in one DB transaction | General database practice (ACID); applying it here is standard engineering | Implemented; **measured against the pre-fix code** |
| Audit logging | Yes [6] | Implemented; not tamper-evident |
| Tamper evidence | Yes [10] | **Not implemented** |
| Conflict-free merging | Yes [9] | Not used (documented server-arbitrated policy) |
| Fault-injection + real-SIGKILL evaluation of an offline clinical PWA | Not found in my retrieved sources (absence not proven) | Done on synthetic workloads |
