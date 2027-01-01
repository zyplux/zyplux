# cz17. [Workspace dependency diagrams](cz17-workspace-graph.test.ts)

## cz17.1 reading workspace dependencies

### cz17.1.1 excludes development workspace dependencies

### cz17.1.2 distinguishes type imports from runtime dependencies

### cz17.1.3 includes Python requirements and merges dual manifests

### cz17.1.4 includes root projects and excludes development requirements

## cz17.2 rendering the shared classification

### cz17.2.1 uses oracle categories and excludes demo and test workspaces

### cz17.2.2 lists foundations and keeps reruns deterministic

### cz17.2.3 respects workspace exclusions and handles empty repositories

### cz17.2.4 retains the previous report when a manifest is invalid

### cz17.2.5 builds a graph from the supplied source snapshot

**Feature.** The graph must reflect the packages and classifications selected for the commit, even when the working directory contains other packages.

**Test.** Create three packages, supply a snapshot containing only one as infrastructure and verify the graph includes just that package in the requested group.
