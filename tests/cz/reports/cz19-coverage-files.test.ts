// @story
import { describe, expect, test } from './reports.ts';

describe('cz19.1 selecting files for coverage', () => {
  test('cz19.1.1 counts untested TypeScript wherever the source oracle requires tests', async ({ reports }) => {
    const expected = ['packages/new/src/view.tsx', 'scripts/validate.ts', 'start.mts', 'build.cts'];
    for (const file of expected) await reports.write(file, 'export const run = () => 1;', { kind: 'infra' });
    await reports.write('apps/web/src/demo.ts', '', { needs_tests: false });
    for (const file of ['types.d.ts', 'types.d.mts', 'types.d.cts', 'server.py']) await reports.write(file, '');
    expect(await reports.coverageFiles()).toEqual(expected);
  });
});
