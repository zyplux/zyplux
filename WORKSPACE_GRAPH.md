# Workspace Dependency Graph

*Which workspace projects depend on each other?*

```mermaid
---
config:
  theme: neo-dark
  layout: elk
---
flowchart LR
    subgraph group_infra["infra"]
        ws_0["zyplux"]
    end
    subgraph group_prod["prod"]
        ws_1["zyplux-setup-pm"]
        ws_2["zyplux-airlock"]
        ws_3["zyplux-cerberus"]
        ws_4["zyplux-clipy"]
        ws_5["cz"]
        ws_6["totchef"]
        ws_7["eslint-config"]
        ws_8["spectra"]
        ws_9["tsconfig"]
        ws_10["util"]
    end
    ws_3 ws_3__ws_2@--> ws_2
    classDef ws_3_edges stroke:#bf67e4,stroke-width:2px
    class ws_3__ws_2 ws_3_edges
    ws_5 ws_5__ws_10@--> ws_10
    classDef ws_5_edges stroke:#e46774,stroke-width:2px
    class ws_5__ws_10 ws_5_edges
    ws_7 ws_7__ws_10@--> ws_10
    classDef ws_7_edges stroke:#d8e467,stroke-width:2px
    class ws_7__ws_10 ws_7_edges
    classDef foundation fill:#2b2b2b,stroke:#888,stroke-dasharray:5 5
```

Arrows show runtime, optional and peer dependencies; dashed arrows indicate type-only TypeScript imports.

Generate with `cz workspace-graph`.
