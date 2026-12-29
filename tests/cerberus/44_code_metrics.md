# 44. [Measuring the Git index](44_code_metrics_test.py)

## 44.1 measuring source content

### 44.1.1 splits typescript into prose code and branches

### 44.1.2 measures each supported grammar without network access

Tests use a deterministic byte tokenizer while exercising real grammar parsers. Normal reports use the o200k_base tokenizer.

### 44.1.3 keeps prose unknown languages and binaries distinct

### 44.1.4 rolls up typescript without counting it twice

## 44.2 selecting files

### 44.2.1 Includes unchanged files and ignores untracked files

The report covers the whole proposed commit. Commit a document, add an untracked source file and verify only the document appears in the totals.

### 44.2.2 Excludes lockfiles and report destinations

### 44.2.3 uses shared source categories in scoped reports

## 44.3 reporting errors

### 44.3.1 Reports missing repositories

### 44.3.2 Refuses to overwrite a linked file

Point the report path at a source file through a symbolic link. Check that generation fails and the source stays intact.

## 44.4 Staged snapshots

### 44.4.1 Measures staged changes without including unstaged edits

Stage additions, edits and a deletion, then edit the same files again. Verify the report still matches the staged snapshot and leaves both the index and working files untouched.

### 44.4.2 Uses staged classification and excludes the report

Classification uses the staged config, and the report excludes itself.

### 44.4.3 Handles staged deletion of the last file

An empty staged snapshot produces zero totals.

### 44.4.4 Preserves report when staged classification is invalid

Generation fails without overwriting the report or changing the index.

### 44.4.5 Counts linked source once

Stage a TypeScript file and a symbolic link to it. Verify the file contributes to the totals once.

### 44.4.6 Unresolved conflicts preserve the previous report

Git skips unresolved files during checkout. The test puts two conflicting versions of a source file in the index and verifies that staged reporting fails with a clear message and leaves the previous report intact.
