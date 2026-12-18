# Input

Pass your output files as they are. The format is detected automatically;
add a flag when detection is ambiguous.

```bash
pqenalyzer web simulation.en
pqenalyzer web --box simulation.box
pqenalyzer web --opt optimization.opt
```

| Output | Files | Explicit selection | Independent axis |
| --- | --- | --- | --- |
| PQ energy | `.en` and matching `.info` | `--pq` | Simulation time, with its recorded unit |
| QMCFC energy | `.en` and matching `.info` | `--qmcfc` | Simulation time or step |
| PQ cell | `.box`; rows `step x y z alpha beta gamma` | `--box` | Simulation step |
| PQ optimizer | `.opt` | `--opt` | Optimization step |

Parsing uses [PQAnalysis](https://github.com/MolarVerse/PQAnalysis).

- **Energy:** the `.info` file supplies labels and units. Single-column PQ
  metadata rows are supported.
- **Box:** parameters include lengths, angles, and `BOX-VOLUME`.
- **Optimizer:** parameters include energy changes, forces, convergence
  states, and limits. State `-1` means not converged, `0` disabled, and `1`
  converged; the first optimizer row is the initialization snapshot. Check
  the PQ log for final completion status.

## Dataset conventions

- **Order.** Files are read in command-line order. A selected parameter uses
  only files containing that parameter, in that order.
- **Joining.** Separate time segments are joined in time order. For example,
  `pqenalyzer run-*.en` passes `run-10.en` before `run-2.en`, but the
  combined series still runs from `run-1.en` to `run-60.en`. Files whose
  times overlap, such as restarts or replicas, keep command-line order.
- **Empty files.** An empty energy file, for example from a job that has
  just started, opens as **waiting for data** and fills in once rows arrive.
  Keep its `.info` beside it, or let PQ write the column header first.
- **Units.** Shared parameter labels must have identical units. A mismatch
  is rejected; units are not converted.
- **Unreadable files.** If one file cannot be read, PQEnalyzer stops and
  names it, for example `Could not read run-7.en (see the message above).`
  Fix or remove that file and start again.
- **Chart axis.** Finite, strictly increasing time across the complete
  sequence is used as the chart axis. A restart, overlap, or invalid time
  switches the axis to samples `1, 2, …, N`; observations retain their order.
  Desktop and browser use the same sequence and axis.
- **Replicas.** Continuation segments should represent the same sampling
  process. Autocorrelation pairs cross file boundaries. Analyze independent
  replicas or changed ensembles in separate sessions when interpreting
  correlation and uncertainty.

Charts may reduce the displayed point count while preserving endpoints,
bucket extrema, and representative missing-value gaps. Statistics and histogram counts use
the full finite data. Missing values appear as gaps; the different analysis
rules are listed in [Analysis](analysis.md#unavailable-estimates).

For reproducible results, retain input files and metadata, file order,
software versions, sampling interval, selected parameter, and any chosen
window or histogram settings.
