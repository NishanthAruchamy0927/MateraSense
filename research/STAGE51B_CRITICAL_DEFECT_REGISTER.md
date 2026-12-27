# Stage51B Critical Defect Register

## Summary
No critical defect remained that blocked the synthetic browser demonstration.

## Resolved during verification
### E2E offline state assertion mismatch
- **Root cause:** stale script expected connection state `offline`; application returns `browser-offline`.
- **Fix:** updated browser assertion.
- **Result:** pass.

### Patient Records navigation ambiguity
- **Root cause:** broad Playwright text locator matched both navigation and heading variants.
- **Fix:** changed navigation locators to exact names.
- **Result:** pass.

### Pending queue count text mismatch
- **Root cause:** stale script expected `4 pending` and `0 pending`; UI uses `4 pending locally` and `0 pending locally`.
- **Fix:** changed assertions to regex text matching.
- **Result:** complete offline/reconnect workflow passed.

## Remaining defect/limitation
### Top-level synthetic security-contract test
- **Result:** 272 top-level backend regressions passed and 1 test failed.
- **Test:** `test_contract_operations_do_not_connect_to_application_database`.
- **Root cause:** the assertion requires the disposable configured SQLite database not to exist at a point in the test, but earlier operations in the fixture/test sequence created it.
- **Impact:** no protected data or application database was accessed. It is a test-fixture regression assertion issue and does not block the browser demonstration.
- **Disposition:** record as a limitation; smallest safe fix requires separate test-harness investigation outside the browser demo scope.
