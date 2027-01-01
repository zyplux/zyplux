import { run } from '@zyplux/util/exec';
import { parseJson } from '@zyplux/util/json';
import { $, readTrimmed } from '@zyplux/util/shell';
import { readFile } from 'node:fs/promises';

import { SourceSnapshotSchema } from './contracts.ts';

export const loadSourceSnapshot = async (directory: string, sourceSnapshot?: string) => {
  const root = sourceSnapshot === undefined ? await readTrimmed($.git.showToplevel(directory)) : directory;
  const json =
    sourceSnapshot === undefined
      ? await run(['uv', 'run', '--no-sync', 'cerberus', 'source-oracle', root]).cwd(root).quiet().text()
      : await readFile(sourceSnapshot, 'utf8');
  return { files: parseJson(json, SourceSnapshotSchema), root };
};
