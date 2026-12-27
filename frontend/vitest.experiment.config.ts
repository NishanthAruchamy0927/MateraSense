// Used only by the experiments (see experiments/EXPERIMENT_REPRODUCTION). Not part of `npm test`.
import { defineConfig } from 'vitest/config';
export default defineConfig({ test: { environment: 'node', include: ['../experiments/scripts/*.experiment.ts'], testTimeout: 120000 } });
