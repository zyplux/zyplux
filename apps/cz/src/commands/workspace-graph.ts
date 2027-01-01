import type { InferValue } from '#optique';

import { argument, command, constant, message, object, option, optional, string, withDefault } from '#optique';
import { writeWorkspaceGraph } from '#workspace-graph';

const pathArgument = withDefault(argument(string({ metavar: 'PATH' })), '.');

const sourceSnapshotOption = optional(
  option('--source-snapshot', string({ metavar: 'FILE' }), {
    description: message`Use Cerberus source classifications for a directory without Git metadata.`,
  }),
);

export const workspaceGraphCommand = command(
  'workspace-graph',
  object({
    command: constant('workspace-graph' as const),
    path: pathArgument,
    sourceSnapshot: sourceSnapshotOption,
  }),
  { brief: message`Write the pnpm and uv workspace dependency diagram.` },
);

export const runWorkspaceGraph = async ({ path, sourceSnapshot }: InferValue<typeof workspaceGraphCommand>) => {
  console.log(`wrote ${await writeWorkspaceGraph(path, sourceSnapshot)}`);
};
