# Stage 17 — MaternaSense AI UI Visual Audit

Audit date: 2026-12-14

## Scope and method

The frontend source directory is `frontend/src`. I inspected the eight application routes in `frontend/src/App.tsx`, the shared layout and status badges, all eight page components, and the frontend test inventory. Visual evidence was reviewed from the 14 manifest-versioned E2E screenshots temporarily extracted from the verified ZIP; no extracted working-copy screenshots were used. No application source was changed except low-risk ARIA/status semantics. No backend or experiment files were changed.

## Route coverage

| Route | Page | Source inspected | Verified ZIP screenshot evidence | Audit result |
|---|---|---|---|---|
| `/` | Overview dashboard | `frontend/src/pages/OverviewDashboard.tsx` | `01_overview_online.png` | Coherent desktop dashboard with clear KPIs and synthetic-data labeling. |
| `/patients` | Patient registry | `frontend/src/pages/PatientRegistry.tsx` | No dedicated manifest screenshot found | Functional table and filters; add-search/accessibility improvements made. |
| `/patients/:id` | Patient workspace | `frontend/src/pages/PatientDetails.tsx` | No dedicated manifest screenshot found | Strong synthetic-label and tab structure; added refresh and tab semantics. |
| `/labour-care-guide` | Observation entry | `frontend/src/pages/LabourCareGuide.tsx` | `02_labour_care_guide.png`, `08_offline_queued.png` | Dense but readable; low-risk success/error live-region semantics added. |
| `/alerts` | Clinical alerts | `frontend/src/pages/ClinicalAlerts.tsx` | `04_alert_detail.png`, `11a_review_warning.png`, `12_conflict.png` | Strong validation/disclaimer and severity hierarchy; drawer is usable at desktop width. |
| `/handover` | Shift handover | `frontend/src/pages/ShiftHandover.tsx` | `05_handover.png`, `09_offline_handover.png` | Clear generator controls and output modes; completion confirmation remains a UI review item. |
| `/signals` | Signal analysis | `frontend/src/pages/SignalAnalysis.tsx` | `06_signal.png` | Clear synthetic/manual-annotation disclaimer; medium-density upload and annotation layout. |
| `/settings` | Settings and synchronisation | `frontend/src/pages/SystemSettings.tsx` | `13_settings.png` | Strong operational visibility, but some lower-level technical copy could be simplified for a reviewer audience. |

Other available routes:

- `/ *` redirects to `/`.
- No separate login, onboarding, or production user-management route exists.

## Existing design strengths

1. The interface uses a consistent local Source Sans 3 font, slate/teal palette, 15px root text, compact cards, and repeatable border/radius patterns.
2. Synthetic/research status is visible in the sidebar and on major patient, observation, alert, and research views.
3. Connectivity, pending sync, offline copy, storage, and review states are visible in the global layout and Settings page.
4. Critical, high, medium, low, stable, review, and pending-sync states use distinct visual treatments.
5. The dashboard has a clear top-level workflow: synthetic cohort, KPIs, patient urgency ranking, and trend panels.
6. Alert detail copy explicitly says alerts are not validated clinical alarms and thresholds are configurable demonstration values.
7. Keyboard focus styling is globally defined, skip-to-content navigation exists, and several states already use semantic `role="status"` or `role="alert"`.
8. The layout remains coherent in the verified desktop screenshots, with no obviously broken page structure or missing primary navigation.

## Issue inventory

### Critical

No critical visual or content issue was identified. The current UI does not present a trained model or validated clinical output, and it prominently disclaims medical-device status.

### Major

| # | Severity | Route / component | Evidence | Defect or inconsistency | Recommended improvement | Status |
|---|---|---|---|---|---|---|
| M1 | Major | `/labour-care-guide` | `02_labour_care_guide.png`; page heading | “WHO Labour Care Guide — Prototype Entry Form” may imply a relationship or compliance claim despite surrounding disclaimers. | Rename to “Labour Observation Entry — Prototype” unless a formal, accurate relationship to the WHO guide is documented and approved. | Documented; no change made |
| M2 | Major | Shared header | Source: `AppLayout.tsx:120-160` | Fixed 14px header and a dense right-side control area can overflow at narrow widths when pending queue, sync, offline, and theme controls are all present. | Test 320/375/768px widths and use wrapping or a compact mobile header pattern. | Documented; no structural change |
| M3 | Major | `/handover` | `ShiftHandover.tsx:handleComplete` | Completing a handover uses a direct action for the locally generated draft and can hide the active summary immediately. | Add an explicit confirmation showing scope and staff names before completion; retain existing offline semantics. | Documented; no behavior change |
| M4 | Major | `/alerts` | `ClinicalAlerts.tsx` and `04_alert_detail.png` | Resolve/escalate/acknowledge actions are prominent and no general confirmation dialog is used for state-changing actions. Offline retry can also preserve pending state. | Use confirmation for resolve/escalate where consequential, and preserve clear pending-saved versus server-applied state. | Documented; no behavior change |

### Minor

| # | Severity | Route / component | Evidence | Defect or inconsistency | Recommended improvement | Status |
|---|---|---|---|---|---|---|
| m1 | Minor | `/patients/:id` | `PatientDetails.tsx` | The refresh control was icon-only with no accessible name. | Added `aria-label="Refresh patient details"`. | Fixed |
| m2 | Minor | `/patients` | `PatientRegistry.tsx` | Search had placeholder text but no accessible name. | Added `aria-label="Search patients"`. | Fixed |
| m3 | Minor | `/patients` | `PatientRegistry.tsx` | Status filter buttons did not expose pressed state. | Added `role="group"`, `aria-label`, and `aria-pressed`. | Fixed |
| m4 | Minor | `/` | `OverviewDashboard.tsx` | Urgency filter buttons lacked a semantic group and pressed state. | Added `role="group"`, `aria-label`, and `aria-pressed`. | Fixed |
| m5 | Minor | `/patients/:id` | `PatientDetails.tsx` | Patient detail tabs had no tab semantics or selected state. | Added `role="tablist"`, `role="tab"`, and `aria-selected`. | Fixed |
| m6 | Minor | `/labour-care-guide` | `LabourCareGuide.tsx` | Observation success/error feedback had no explicit live-region semantics. | Added `role="alert"` to submission errors and `role="status" aria-live="polite"` to success. | Fixed |
| m7 | Minor | `/settings` | `13_settings.png` | Technical storage and access-control language is dense for a journal reviewer. | Add short definitions/tooltips for “persistent storage,” shared token, and cached copy. | Documented |
| m8 | Minor | `/` and `/patients` | Desktop screenshots | Wide tables may become dense on laptop resolutions and require horizontal scrolling. | Add sticky key columns or reduce secondary columns at medium widths. | Documented |
| m9 | Minor | `/patients/:id` | Source | Tab panels are not yet linked to tabs with `aria-controls`/`role="tabpanel"`. | Add complete tab/tabpanel semantics if a follow-up accessibility pass is performed. | Documented |
| m10 | Minor | All pages | Source | Loading states vary from text-only placeholders to absent refresh feedback. | Standardize loading/refresh status components with live regions. | Documented |
| m11 | Minor | `/signals` | `06_signal.png` | “Link to Synthetic Patient” and “Ward Demo” are clear, but uploaded SVG is an input format and may require a security-specific explanation. | Keep manual upload controls, but document accepted image types and backend validation in UI help text if needed. | Documented |

### Cosmetic

| # | Severity | Route / component | Evidence | Defect or inconsistency | Recommended improvement | Status |
|---|---|---|---|---|---|---|
| c1 | Cosmetic | `/labour-care-guide` | `02_labour_care_guide.png` | Twelve field-like controls and right-side history create a dense form. | Increase vertical spacing slightly and use fieldset groups for vital signs, symptoms, and documentation. | Documented |
| c2 | Cosmetic | `/alerts` | `04_alert_detail.png` | Drawer and list compete for horizontal space at 1440px, but desktop readability remains usable. | Test a narrower 390px drawer or 420px drawer and reduce metadata line wrapping. | Documented |
| c3 | Cosmetic | `/settings` | `13_settings.png` | Large status cards, queue card, and capability table create a long page. | Group into “Connectivity”, “Storage”, “Synchronisation”, and “Configuration” sections with clearer hierarchy. | Documented |
| c4 | Cosmetic | Shared layout | Screenshots | Sidebar and card typography are consistent but largely text/dense, with limited branded illustration or data-visual hierarchy. | Preserve restraint; avoid adding clinical imagery or AI claims. | Documented |

## Low-risk changes made

Changes are limited to semantic markup and accessible names. No business logic, API, database, threshold, offline behavior, or visual layout was changed:

- `frontend/src/pages/PatientDetails.tsx`: refresh control accessible name; patient-detail tabs use `role="tablist"`, `role="tab"`, and `aria-selected`.
- `frontend/src/pages/PatientRegistry.tsx`: patient search accessible name; status filter uses a labeled group and `aria-pressed`.
- `frontend/src/pages/OverviewDashboard.tsx`: urgency filter uses a labeled group and `aria-pressed`.
- `frontend/src/pages/LabourCareGuide.tsx`: submission error uses `role="alert"`; submission success uses `role="status"` and `aria-live="polite"`.

No Tailwind, font, color, card, routing, or source logic was changed beyond these attributes.

## Verification

### Frontend tests

Command: `npm test`

Result: 4 test files passed, 56 tests passed, 0 failed.

### TypeScript compilation

Command: `npx tsc -b --pretty false`

Result: passed with no reported TypeScript errors.

### Production build

Command: `npm run build`

Result: passed. 2,125 modules transformed. 17 dist files totaling approximately 1.157 MB. The build emitted the existing large-chunk warning; no build failure occurred.

### Build warnings

- Zod pure-annotation comments may be removed by esbuild; this is a dependency/build-tool warning, not an application compile error.
- The main JavaScript chunk is 915.23 kB, with a 900 kB chunk-size warning.

## UI readiness assessment

### Strengths for a reviewer demonstration

- Clear synthetic-data disclosure.
- Strong overview-to-detail navigation.
- Visible connectivity, pending-sync, and offline-state indicators.
- Alert severity and alert-history presentation are understandable.
- The Labour Care Guide and Signal Analysis pages clearly avoid claims of validated clinical automation.
- The screenshot set demonstrates coherent desktop layouts and no obvious missing primary navigation.

### Unresolved limitations

- No live mobile/responsive screenshot evidence was inspected.
- No browser automation visual pass was performed beyond the existing screenshots.
- The 14 extracted working screenshots differ from the manifest/ZIP versions, so visual evidence should use ZIP screenshot copies.
- Mobile header wrapping, handover confirmation, and alert-action confirmation need follow-up.
- Complete tabpanel semantics and loading-state standardization remain accessibility improvements.
- Main bundle size and code-splitting are quality concerns, not UI behavior defects.

## Final status

**UI READY WITH MINOR VISUAL LIMITATIONS**

The interface is coherent and suitable for a desktop journal/conference live demonstration with the listed low-risk limitations disclosed. Mobile/responsive visual verification and the major follow-up items above are still recommended before any stronger readiness claim.