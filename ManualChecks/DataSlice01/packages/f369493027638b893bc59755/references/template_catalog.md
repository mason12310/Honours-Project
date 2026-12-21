# Local Template Catalog

This catalog lists reusable templates bundled with the skill. Treat templates as starting points, not final answers.

| Template | Use For | Main Libraries |
| --- | --- | --- |
| `flowchart_process.tex` | flowcharts, CONSORT, data-flow, workflow pipelines | `arrows.meta`, `positioning`, `shapes.geometric` |
| `graph_network.tex` | complete graphs, neural nets, dependency networks | `arrows.meta`, `calc` |
| `tree_hierarchy.tex` | decision trees, probability trees, family trees | `trees`, `positioning` |
| `state_machine.tex` | automata, finite-state machines, control states | `automata`, `positioning`, `arrows.meta` |
| `feedback_system.tex` | control systems, signal flow, Kalman-like blocks | `positioning`, `calc`, `arrows.meta` |
| `logic_circuit.tex` | logic gates, ports, circuit-like diagrams | `circuits.logic.US`, `positioning` |
| `geometry_angles.tex` | triangles, angles, free-body diagrams, geometry | `angles`, `quotes`, `calc`, `arrows.meta` |
| `pgfplots_chart.tex` | line plots, scatter plots, bar charts | `pgfplots` |
| `dense_grid.tex` | periodic tables, matrices, labeled grids | `matrix`, `fit` |
| `mindmap_radial.tex` | mindmaps, radial concept maps | `mindmap` |
| `bayesian_network.tex` | Bayesian networks, graphical models, plates | `positioning`, `fit`, `arrows.meta` |
| `revision_overlay.tex` | highlight edits, before/after overlays | `backgrounds`, `fit`, `positioning` |

Selection heuristic:

1. Choose by topology first: chain, graph, tree, grid, radial, circuit, plot.
2. Then adapt geometry: orientation, spacing, alignment, containment.
3. Then adapt style and labels.
4. For revision, preserve original node names when possible.
