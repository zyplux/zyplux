# 4. [Keeping workflows on the workspace toolchain](4_workflow_toolchain_only_test.py)

## 4.1 flagging workflows that install extra tools

### 4.1.1 flags a github action that sets up a disallowed tool

### 4.1.2 flags a github action recognized by the install action naming convention

### 4.1.3 flags a shell command that installs a tool

### 4.1.4 flags apt install with flags before the subcommand

### 4.1.5 flags piping a downloaded script into a shell

### 4.1.6 requires the shared package manager setup action

## 4.2 avoiding false positives on legitimate workflow steps

### 4.2.1 passes when workflows only set up the workspace toolchain

### 4.2.2 does not flag npm publish as a tool install

### 4.2.3 does not flag a download that never reaches a shell

### 4.2.4 accepts the shared package manager setup

## 4.3 scoping the scan to repos with workflows

### 4.3.1 skips repos with no workflow files to scan

### 4.3.2 checks only yaml files directly in the workflows directory

Only files that GitHub Actions treats as workflows should trigger toolchain findings. The same install command appears in two workflows, a Markdown file and a nested example. Only the top-level `.yml` and `.yaml` files produce findings.

### 4.3.3 rechecks new and edited workflows in the same checkout

A later check must see changes written through the same repository instance. The check skips an empty directory, accepts a newly added workflow and reports the tool installation after an edit.

## 4.4 handling unreadable workflow files

### 4.4.1 errors when a workflow file is not valid yaml
