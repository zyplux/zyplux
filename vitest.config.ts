import type { ViteUserConfig } from 'vitest/config';

import { loadCoverageFiles } from '@zyplux/cz/coverage-files';
import { JournaldReporter } from '@zyplux/spectra/journald-reporter';
import { configDefaults } from 'vitest/config';

const journalReporter = new JournaldReporter({ identifier: 'zyplux' });

export default {
  test: {
    coverage: {
      enabled: true,
      include: await loadCoverageFiles(import.meta.dirname),
      provider: 'istanbul',
      thresholds: {
        branches: 90,
        functions: 90,
        lines: 90,
        statements: 90,
      },
    },
    isolate: false,
    projects: ['tests/eslint-config', 'tests/cz', 'tests/util-ts', 'tests/tsconfig', 'tests/spectra'],
    reporters: [...configDefaults.reporters, journalReporter],
    restoreMocks: true,
    unstubEnvs: true,
    unstubGlobals: true,
  },
} satisfies ViteUserConfig;
