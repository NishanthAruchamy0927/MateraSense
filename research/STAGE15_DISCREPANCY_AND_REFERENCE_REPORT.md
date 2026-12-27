# Stage 15: Discrepancy and Reference Report

Audit date: 2026-12-14

## 1. Audit scope

This report is read-only. It compares the 14 extracted E2E screenshot files with `RELEASE_MANIFEST.md` and with corresponding entries in `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release_final.zip`. It also verifies the available metadata for reference [11]. No screenshot, ZIP, manifest, source, script, result, database, manuscript, checklist, or previous report was modified.

## 2. Screenshot discrepancy table

The following table reports the extracted working-copy file, manifest entry, and verified ZIP entry. For every file, extracted size and SHA-256 differ from both the manifest and ZIP versions. Every path exists and is included in the ZIP. The ZIP entry size and SHA-256 match the manifest exactly.

| Relative path | Extracted exists | Extracted size | Extracted SHA-256 | Manifest size | Manifest SHA-256 | ZIP included | ZIP size | ZIP SHA-256 | Discrepancy type |
|---|---|---:|---|---:|---|---|---:|---|---|
| `e2e/screenshots/01_overview_online.png` | Yes | 183971 | `941a19e937b3c671e37e1e8c9d87ddca81bbf9a9f2f56622ccebd8bb78e7b3b3` | 190246 | `e19e42bef08e003e0dbc7861327dba82434cb23451e6375d19bc017e621e1ede` | Yes | 190246 | `e19e42bef08e003e0dbc7861327dba82434cb23451e6375d19bc017e621e1ede` | Size + content hash mismatch |
| `e2e/screenshots/02_labour_care_guide.png` | Yes | 114765 | `69b02744963199e5421eeb07a82d0da27d624baa709339b617c3dd440da6b022` | 126102 | `21743bc8452e160b8642dbae056663a02e577ee56d269ca093b1473773d8d8cc` | Yes | 126102 | `21743bc8452e160b8642dbae056663a02e577ee56d269ca093b1473773d8d8cc` | Size + content hash mismatch |
| `e2e/screenshots/03_research_panel.png` | Yes | 132833 | `f5c554decb7831f1dbbd74fc83af92e5ef1bf1d5af868cfd48f1e057fc58e36e` | 136517 | `fb6217bf8cb4ae250b9d096604758c59145da1aa76de3ce8806c3869b2c52b20` | Yes | 136517 | `fb6217bf8cb4ae250b9d096604758c59145da1aa76de3ce8806c3869b2c52b20` | Size + content hash mismatch |
| `e2e/screenshots/04_alert_detail.png` | Yes | 191602 | `344513c91cabef7afe8de582f3e0b2aded0da42758c90bbf6d9936cc03a3cea5` | 181876 | `7b54438ac9a936ff12bed13f9e46d172e3ad156caa1138fd6cb18ad00f2251a0` | Yes | 181876 | `7b54438ac9a936ff12bed13f9e46d172e3ad156caa1138fd6cb18ad00f2251a0` | Size + content hash mismatch |
| `e2e/screenshots/05_handover.png` | Yes | 140658 | `2294184942410df00ca58b2ae9c8ef4514ad01147e98a10108f5c4c03232e7c1` | 146811 | `8797e5019a49aada1234a66fed9eb907ce7b0e23bded6494eeb48b6fe4881d51` | Yes | 146811 | `8797e5019a49aada1234a66fed9eb907ce7b0e23bded6494eeb48b6fe4881d51` | Size + content hash mismatch |
| `e2e/screenshots/06_signal.png` | Yes | 114407 | `02eba81d149c3721bf4e021ff115a6ddbb0c205b8d74867bb192452afb07080a` | 120240 | `f2e123c220a47b90a3bb568958e5aa1716d9c433654742c90e619b2a6a07c9cf` | Yes | 120240 | `f2e123c220a47b90a3bb568958e5aa1716d9c433654742c90e619b2a6a07c9cf` | Size + content hash mismatch |
| `e2e/screenshots/07_offline_overview.png` | Yes | 188959 | `7d542b65953ee336dec6e1620ce7d06158d28d05ede54e2f18b20689cdeb5667` | 194802 | `5367bd6c40d383c2662c51b556d996e1cae42f274c1f932f8b19059ba5084472` | Yes | 194802 | `5367bd6c40d383c2662c51b556d996e1cae42f274c1f932f8b19059ba5084472` | Size + content hash mismatch |
| `e2e/screenshots/08_offline_queued.png` | Yes | 142405 | `cea16beb67ff1020a1595aea85d3af713090cb109c493e7a400f377dc90ad848` | 146898 | `72e880640c7527799392b01df664bc2ae312f1c62df1a52ad194553535396dbc` | Yes | 146898 | `72e880640c7527799392b01df664bc2ae312f1c62df1a52ad194553535396dbc` | Size + content hash mismatch |
| `e2e/screenshots/09_offline_handover.png` | Yes | 152587 | `2aaaf1665d294b2a325cfcd4d9076bdb0fb7244d8e3f2916a00208d9a1f50997` | 156700 | `37b764efa7ffada0e65e45a2420493ee833678a737ae5a5103631e956e4ffaed` | Yes | 156700 | `37b764efa7ffada0e65e45a2420493ee833678a737ae5a5103631e956e4ffaed` | Size + content hash mismatch |
| `e2e/screenshots/10_offline_queue.png` | Yes | 163516 | `b80ef1483bc28e437975417926ac65e9bb62bf1390e9e3d5361b44b4bc197d70` | 166270 | `5227ad9142759f14b8dbdeff8406d815ab17189c08a45e92fd2a9b2c9f524c3d` | Yes | 166270 | `5227ad9142759f14b8dbdeff8406d815ab17189c08a45e92fd2a9b2c9f524c3d` | Size + content hash mismatch |
| `e2e/screenshots/11_synced.png` | Yes | 164104 | `d4fd0edd2d67d8395846cec82f19a65e38a1c3720f2040b77b80d28e8dff4fb7` | 168946 | `ea0576ff52854b63f7dc45b1885a33f509c244c49f62473fb038b56adb6d2169` | Yes | 168946 | `ea0576ff52854b63f7dc45b1885a33f509c244c49f62473fb038b56adb6d2169` | Size + content hash mismatch |
| `e2e/screenshots/11a_review_warning.png` | Yes | 171411 | `b626738e15b19a415e2d874a0dadc29f4d0f4946e344de685b37911ce11f8de0` | 175986 | `edd4705754fb070d4af0b2317df80e64e885f279f1d1042d6aa590060da439e9` | Yes | 175986 | `edd4705754fb070d4af0b2317df80e64e885f279f1d1042d6aa590060da439e9` | Size + content hash mismatch |
| `e2e/screenshots/12_conflict.png` | Yes | 168647 | `f5d235a4531413ee96fafad23b44755d393bc814b319eadc3c32299252b6a58f` | 173670 | `f9c22f2b6c1a51009ec40c680d3f65040688c108a0a4422489e79f06728635e7` | Yes | 173670 | `f9c22f2b6c1a51009ec40c680d3f65040688c108a0a4422489e79f06728635e7` | Size + content hash mismatch |
| `e2e/screenshots/13_settings.png` | Yes | 166221 | `d53fcbad29d2c5d33c8b2e7d82f6548ebfde467d6d23fcd170ea1b190caa1c43` | 170136 | `b3ebb8619305ee79482e4e641caae8d5b3e99e86d873f0afe7106dd99d0dc946` | Yes | 170136 | `b3ebb8619305ee79482e4e641caae8d5b3e99e86d873f0afe7106dd99d0dc946` | Size + content hash mismatch |

No missing manifest entries, case-sensitive path discrepancies, or timestamp-only differences were identified for these 14 files. The mismatch is actual file size plus actual content hash. No screenshot dimensions or visual comparison was used to infer the cause.

## 3. ZIP-versus-extracted comparison

All 14 files exist in the extracted directory and in the verified ZIP. The extracted copies are different from the ZIP copies in both size and SHA-256. The corresponding ZIP entries exactly equal the standalone manifest's recorded size and SHA-256.

No extracted screenshot should be used as the manifest-versioned evidence copy until the owner confirms why the extracted working copies differ. The preserved extracted copies should not be deleted or replaced.

## 4. Internal manifest validity

The standalone manifest `RELEASE_MANIFEST.md` has 273 listed files and a SHA-256 of `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E`, matching the Stage 14 recorded value.

A read-only ZIP comparison found:

- Manifest entries: 273
- Missing ZIP entries: 0
- ZIP size mismatches: 0
- ZIP SHA-256 mismatches: 0

The verified ZIP is internally consistent with its embedded manifest. It remains the authoritative frozen screenshot source for these 14 files.

## 5. Verified facts and unresolved causes

Verified facts:

- The 14 extracted screenshot files exist.
- All 14 differ in size and SHA-256 from their manifest entries.
- All 14 corresponding ZIP entries match the manifest size and SHA-256.
- The ZIP remains readable and internally consistent.
- No screenshot was modified during Stage 15.
- Existing audit/report text does not identify a screenshot replacement, regeneration, normalization, or extraction cause.

Unresolved cause:

- The cause of the extracted-versus-ZIP screenshot difference is unknown. The retained evidence does not establish whether the working-copy files were replaced, regenerated, captured differently, or copied from a different build state.
- No timestamp-only difference can explain the mismatch because both size and hash differ.

## 6. Authoritative reviewer source

Use the verified ZIP as the authoritative frozen evidence source for screenshot reproduction and checksum verification.

Use the extracted working directory for post-ZIP Stage 11–15 documentation, Stage 13 text corrections, source files, scripts, raw results, and analysis scripts, with this limitation:

- The 14 extracted screenshots should be treated as unverified working copies until reconciled by the owner.

Do not create or rely on a new package. The existing ZIP must remain unchanged.

## 7. Reference [11] bibliographic findings

The exact citation is:

`Google, “Design guidelines for offline and sync,” Open Health Stack documentation. https://developers.google.com/open-health-stack/design/offline-sync-guideline (accessed Dec. 13, 2026).`

Verified metadata:

- Corporate author/source: Google / Google for Developers.
- Product/project name: Open Health Stack.
- Exact page title: `Design Guidelines for Offline & Sync | Open Health Stack | Google for Developers`.
- Document type: corporate technical web documentation, not a journal or conference publication.
- Stable official URL: `https://developers.google.com/open-health-stack/design/offline-sync-guideline`.
- Access date recorded in the project: 2026-12-13.
- HTTP response: 200 in the audit pass.
- HTTP `Last-Modified` header observed: `Tue, 23 Jul 2024 17:08:47 GMT`.

Not established:

- Formal publication year as an author-visible citation year.
- Author list or named individual authors.
- Volume.
- Issue.
- Article number.
- Page numbers.
- DOI.
- Formal publication or proceedings name beyond Open Health Stack / Google for Developers.

The `Last-Modified` header is evidence of an HTTP snapshot response update, not a formal publication year, and it should not be presented as the document's publication year.

Recommended citation for the actual source type:

`Google, “Design Guidelines for Offline & Sync,” Open Health Stack, Google for Developers, https://developers.google.com/open-health-stack/design/offline-sync-guideline (accessed Dec. 13, 2026).`

If the project requires publication year in a venue-specific style, the year should remain `[n.d.]` or another venue-appropriate “no date” form until an official page-date/publication record is found. Do not invent a year.

## 8. Remaining human-confirmation actions

- Author must confirm whether the 14 extracted screenshot files are known working copies from a different capture/build or whether they were replaced without updating the manifest.
- Author should decide whether to keep, relabel, or regenerate those screenshot evidence copies, but must not alter or normalize them during this review stage.
- External reviewer should use the verified ZIP screenshot entries and document that extracted screenshots are not manifest-identical.
- Reference [11] publication year and formal named-author status require external confirmation only if a venue requires this metadata. The existing corporate web-document format is sufficient for the present evidence-only citation, with no DOI inferred.
- A formal independent reviewer must still inspect the transaction, concurrency, experiments, and literature claims.

## 9. Status

**DISCREPANCIES DOCUMENTED — REVIEW CAN PROCEED USING VERIFIED ZIP**
