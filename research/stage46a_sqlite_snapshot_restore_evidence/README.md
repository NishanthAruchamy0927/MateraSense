# Stage46A SQLite snapshot/restore evidence

This new evidence directory is reserved for Stage46A synthetic-only results. It must not contain application data, protected database material, credentials, or copied prior-stage evidence. The test run writes only JSON records here; disposable SQLite source, snapshot, and restored databases live under a unique owned system-temporary root and are removed after ownership-checked teardown.
