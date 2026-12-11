import { ensure } from '@zyplux/util/assert';
import { poll } from '@zyplux/util/poll';
import { $, readTrimmed } from '@zyplux/util/shell';

import type { InferValue } from '#optique';

import { command, constant, message, object, option } from '#optique';

export const pushBranchCommand = command(
  'push-branch',
  object({
    command: constant('push-branch' as const),
    flip: option('--flip', {
      description: message`With --ready, convert an existing ready PR to draft before pushing.`,
    }),
    hold: option('--hold', {
      description: message`With --ready, leave auto-merge disabled so the caller decides when to merge.`,
    }),
    ready: option('-r', '--ready', {
      description: message`After pushing, mark the PR ready if it is a draft and enable auto-merge.`,
    }),
  }),
  {
    aliases: ['p'],
    brief: message`Push the current branch and open or advance its PR.`,
  },
);

type PushBranchConfig = InferValue<typeof pushBranchCommand>;

const SHORT_SHA_LENGTH = 7;
const shortSha = (sha: string) => sha.slice(0, SHORT_SHA_LENGTH);

const readRemoteHead = async (branch: string) => {
  const refLine = await readTrimmed($.git.lsRemote('origin', `refs/heads/${branch}`));
  return refLine.split(/\s+/, 1)[0] ?? '';
};

export const runPushBranch = async ({ flip, hold, ready }: PushBranchConfig) => {
  ensure(!flip || ready, '--flip requires --ready');
  ensure(!hold || ready, '--hold requires --ready');

  const branch = await readTrimmed($.git.revParse('HEAD', { abbrevRef: true }));
  ensure(branch.length > 0, 'not on any branch (detached HEAD?)');
  ensure(branch !== 'main', 'refusing to run on main');

  const [pr] = await $.gh.pr.list({ head: branch, json: ['state'], state: 'all' });
  const existing = pr?.state;
  if (existing === 'MERGED') {
    console.log(`PR merged; switching to main and deleting local branch '${branch}'`);
    await $.git.checkout('main');
    await $.git.pull({ ffOnly: true });
    await $.git.branch(branch, { delete: true, force: true });
    return;
  }

  const localHead = await readTrimmed($.git.revParse('HEAD'));
  const currentPr = ready && existing === 'OPEN' ? await $.gh.pr.view({ json: ['isDraft'] }) : undefined;
  const isAlreadyReady = currentPr?.isDraft === false;
  const willFlipToDraft = flip && isAlreadyReady;
  if (willFlipToDraft) {
    await $.gh.pr.ready({ undo: true });
    await poll(() => $.gh.pr.view({ json: ['isDraft'] }), {
      onExpiry: 'PR did not enter draft state before push; aborting so the push is not seen on a ready PR',
      until: ({ isDraft }) => isDraft,
    });
    console.log(`flip: GitHub confirms PR is draft (was ready, HEAD ${shortSha(localHead)})`);
  }

  await $.git.push('origin', branch, { setUpstream: true });
  const pushedHead = await readRemoteHead(branch);
  ensure(
    pushedHead === localHead,
    `push did not land: origin/${branch} is at ${shortSha(pushedHead)}, not ${shortSha(localHead)}`,
  );
  console.log(`push: GitHub confirms origin/${branch} is at ${shortSha(pushedHead)}`);

  if (existing !== 'OPEN') {
    await $.gh.pr.create({ base: 'main', body: '', draft: true, title: branch });
  }

  const { url } = await $.gh.pr.view({ json: ['url'] });
  if (!ready) {
    console.log(`PR (draft): ${url}`);
    return;
  }

  if (!isAlreadyReady || willFlipToDraft) {
    await $.gh.pr.ready();
    await poll(() => $.gh.pr.view({ json: ['isDraft'] }), {
      onExpiry: 'PR did not reach ready state; check the PR on GitHub',
      until: ({ isDraft }) => !isDraft,
    });
  }
  console.log(
    willFlipToDraft ? 'flip: GitHub confirms PR is ready (draft→push→ready done)' : 'GitHub confirms PR is ready',
  );

  if (hold) {
    await $.gh.pr.disableAutoMerge();
    console.log(`PR ready, auto-merge held: ${url}`);
    return;
  }

  const { mergeStateStatus } = await poll(() => $.gh.pr.view({ json: ['mergeStateStatus'] }), {
    attempts: 10,
    onExpiry: 'merge state stayed UNKNOWN; check the PR on GitHub',
    while: pr => pr.mergeStateStatus === 'UNKNOWN',
  });
  ensure(mergeStateStatus !== 'DIRTY', 'merge conflict with main — rebase or resolve, then retry');

  if (mergeStateStatus === 'CLEAN') {
    await $.gh.pr.merge({ deleteBranch: true, squash: true });
    console.log(`PR merged: ${url}`);
  } else {
    await $.gh.pr.merge({ auto: true, deleteBranch: true, squash: true });
    console.log(`PR ready, auto-merge scheduled (${mergeStateStatus}): ${url}`);
  }
};
