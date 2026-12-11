// @story
// unparametrized
import { describe, expect, test } from './repositories.ts';

const PR_URL = 'https://github.com/zyplux/zyplux/pull/1';

describe('cz9. Pushing a branch and advancing its draft PR', () => {
  describe('cz9.1 validating preconditions', () => {
    test('cz9.1.1 rejects --hold without --ready', async ({ cz, shell }) => {
      await expect(cz.run('push-branch', '--hold')).rejects.toThrow('--hold requires --ready');
      expect(shell).not.toHaveRunMatching('git rev-parse');
    });

    test('cz9.1.2 rejects a detached HEAD', async ({ cz, repo }) => {
      repo.setCurrentBranch('');

      await expect(cz.run('push-branch')).rejects.toThrow('not on any branch');
    });

    test('cz9.1.3 refuses to run on main', async ({ cz, repo }) => {
      repo.setCurrentBranch('main');

      await expect(cz.run('push-branch')).rejects.toThrow('refusing to run on main');
    });

    test('cz9.1.4 rejects --flip without --ready', async ({ cz, shell }) => {
      await expect(cz.run('push-branch', '--flip')).rejects.toThrow('--flip requires --ready');
      expect(shell).not.toHaveRunMatching('git rev-parse');
    });
  });

  describe('cz9.2 cleaning up after a merged PR', () => {
    test('cz9.2.1 switches to main and deletes the local branch once its PR is merged', async ({ cz, repo, shell }) => {
      repo.setCurrentBranch('feat-x');
      repo.setPrListState('MERGED');

      await cz.run('push-branch');

      expect(shell).toHaveRun('git checkout main');
      expect(shell).toHaveRun('git pull --ff-only');
      expect(shell).toHaveRun('git branch --delete --force feat-x');
      expect(shell).not.toHaveRunMatching('git push');
    });
  });

  describe('cz9.3 pushing and opening a new draft PR', () => {
    test('cz9.3.1 pushes the branch and opens a draft PR when none exists yet', async ({ cz, logs, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('');
      repo.queuePrFields({ url: PR_URL });

      await cz.run('push-branch');

      expect(shell).toHaveRun('git push --set-upstream origin feat-x');
      expect(shell.calls).toContainEqual({
        argv: ['pr', 'create', '--base', 'main', '--body', '', '--draft', '--title', 'feat-x'],
        program: 'gh',
      });
      expect(logs).toHaveLogged(`PR (draft): ${PR_URL}`);
      expect(shell).not.toHaveRunMatching('gh pr ready');
    });

    test('cz9.3.2 rejects a push that does not land on the expected head', async ({ cz, repo, shell }) => {
      repo.setCurrentBranch('feat-x');
      repo.setHeadSha('sha-local');
      repo.setPrListState('');
      repo.setRemoteBranchSha('feat-x', 'sha-elsewhere');

      await expect(cz.run('push-branch')).rejects.toThrow('push did not land');
      expect(shell).not.toHaveRunMatching('gh pr create');
    });
  });

  describe('cz9.4 pushing updates to an already-ready PR', () => {
    test('cz9.4.1 refreshes an unchanged PR through its required checks', async ({ cz, logs, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('OPEN');
      repo.queuePrFields({
        isDraft: [false, true, false],
        mergeStateStatus: 'CLEAN',
        url: PR_URL,
      });

      await cz.run('push-branch', '--ready', '--flip');

      expect(shell.commandsMatching('gh pr ready')).toEqual(['gh pr ready --undo', 'gh pr ready']);
      expect(logs).toHaveLogged('flip: GitHub confirms PR is draft (was ready, HEAD sha-loc)');
      expect(shell).toHaveRun('git push --set-upstream origin feat-x');
      expect(logs).toHaveLogged('flip: GitHub confirms PR is ready (draft→push→ready done)');
      expect(shell).not.toHaveRunMatching('gh api');
      expect(shell).toHaveRun('gh pr merge --delete-branch --squash');
    });

    test('cz9.4.2 pushes between the draft and ready transitions', async ({ cz, repo, shell }) => {
      repo.setCurrentBranch('feat-x');
      repo.setHeadSha('sha-local');
      repo.setPrListState('OPEN');
      repo.queuePrFields({ isDraft: [false, true, false], mergeStateStatus: 'CLEAN', url: PR_URL });
      repo.setRemoteBranchSha('feat-x', 'sha-local');

      await cz.run('push-branch', '--ready', '--flip');

      expect(shell).not.toHaveRunMatching('gh repo view');
      expect(shell).not.toHaveRunMatching('gh api');
      expect(shell.commandsMatching(/gh pr ready|git push/u)).toEqual([
        'gh pr ready --undo',
        'git push --set-upstream origin feat-x',
        'gh pr ready',
      ]);
    });

    test('cz9.4.3 rejects when the PR never reports draft state', async ({ cz, repo, shell }) => {
      repo.setCurrentBranch('feat-x');
      repo.setHeadSha('sha-local');
      repo.setPrListState('OPEN');
      repo.queuePrFields({ isDraft: false });
      repo.setRemoteBranchSha('feat-x', 'sha-remote-old');

      await expect(cz.run('push-branch', '--ready', '--flip')).rejects.toThrow(
        'PR did not enter draft state before push',
      );
      expect(shell).not.toHaveRunMatching('git push');
    });

    test('cz9.4.4 keeps the PR ready during a push by default', async ({ cz, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('OPEN');
      repo.queuePrFields({ isDraft: false, mergeStateStatus: 'BLOCKED', url: PR_URL });

      await cz.run('push-branch', '--ready');

      expect(shell.commandsMatching(/gh pr ready|git push|gh pr merge/u)).toEqual([
        'git push --set-upstream origin feat-x',
        'gh pr merge --auto --delete-branch --squash',
      ]);
    });
  });

  describe('cz9.5 flipping a draft PR back to ready', () => {
    test('cz9.5.1 flips an existing draft PR to ready after pushing', async ({ cz, logs, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('OPEN');
      repo.queuePrFields({ isDraft: [true, false], mergeStateStatus: 'CLEAN', url: PR_URL });

      await cz.run('push-branch', '--ready');

      expect(shell.commandsMatching(/gh pr ready|git push/u)).toEqual([
        'git push --set-upstream origin feat-x',
        'gh pr ready',
      ]);
      expect(logs).toHaveLogged('GitHub confirms PR is ready');
      expect(shell).toHaveRun('gh pr merge --delete-branch --squash');
      expect(logs).toHaveLogged(`PR merged: ${PR_URL}`);
    });

    test('cz9.5.2 holds auto-merge when --hold is set', async ({ cz, logs, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('OPEN');
      repo.queuePrFields({ isDraft: [true, false], url: PR_URL });

      await cz.run('push-branch', '--hold', '--ready');

      expect(shell.commandsMatching('gh pr merge')).toEqual(['gh pr merge --disable-auto']);
      expect(logs).toHaveLogged(`PR ready, auto-merge held: ${PR_URL}`);
    });

    test('cz9.5.3 rejects when the PR never returns to ready state', async ({ cz, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('');
      repo.queuePrFields({ isDraft: true, url: PR_URL });

      await expect(cz.run('push-branch', '--ready')).rejects.toThrow(
        'PR did not reach ready state; check the PR on GitHub',
      );
      expect(shell).not.toHaveRunMatching('gh pr merge');
    });
  });

  describe('cz9.6 merging a ready PR', () => {
    test('cz9.6.1 marks a new PR ready and merges when the merge state is clean', async ({ cz, logs, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('');
      repo.queuePrFields({ isDraft: false, mergeStateStatus: 'CLEAN', url: PR_URL });

      await cz.run('push-branch', '--ready');

      expect(shell.commandsMatching(/git push|gh pr create|gh pr ready|gh pr merge/u)).toEqual([
        'git push --set-upstream origin feat-x',
        'gh pr create --base main --body  --draft --title feat-x',
        'gh pr ready',
        'gh pr merge --delete-branch --squash',
      ]);
      expect(logs).toHaveLogged(`PR merged: ${PR_URL}`);
    });

    test('cz9.6.2 rejects a dirty merge state', async ({ cz, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('');
      repo.queuePrFields({ isDraft: false, mergeStateStatus: 'DIRTY', url: PR_URL });

      await expect(cz.run('push-branch', '--ready')).rejects.toThrow('merge conflict');
      expect(shell).not.toHaveRunMatching('gh pr merge');
    });

    test('cz9.6.3 schedules auto-merge for any other mergeable state', async ({ cz, logs, repo, shell }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('');
      repo.queuePrFields({ isDraft: false, mergeStateStatus: 'BEHIND', url: PR_URL });

      await cz.run('push-branch', '--ready');

      expect(shell).toHaveRun('gh pr merge --auto --delete-branch --squash');
      expect(logs).toHaveLogged(`PR ready, auto-merge scheduled (BEHIND): ${PR_URL}`);
    });

    test('cz9.6.4 rejects when the merge state stays UNKNOWN', async ({ cz, repo, shell, sleep }) => {
      repo.syncFeatureBranch('feat-x', 'sha-local');
      repo.setPrListState('');
      repo.queuePrFields({ isDraft: false, mergeStateStatus: 'UNKNOWN', url: PR_URL });

      await expect(cz.run('push-branch', '--ready')).rejects.toThrow(
        'merge state stayed UNKNOWN; check the PR on GitHub',
      );
      expect(shell).not.toHaveRunMatching('gh pr merge');
      const attempts = 10;
      const intervalMs = 1000;
      expect(sleep).toHaveBeenCalledTimes(attempts - 1);
      expect(sleep).toHaveBeenLastCalledWith(intervalMs);
    });
  });
});
