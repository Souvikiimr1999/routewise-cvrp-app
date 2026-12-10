# ROUTEWISE

**ROUTEWISE — Intelligent Vehicle Routing & Optimisation System** is a local-first Streamlit dashboard for the single-depot Capacitated Vehicle Routing Problem (CVRP). It reads standard `.vrp` uploads in memory, builds routes with a hand-implemented Clarke–Wright savings heuristic, improves them with 2-opt, relocate and swap moves, and performs seeded perturbations to escape local minima.

## Run on Windows

Open PowerShell in this project folder and run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL Streamlit prints, then upload a compatible `.vrp` file. An optimization begins only when you press **Start optimisation**. The default benchmark uses the file's original capacity, unrestricted homogeneous fleet, integer EUC_2D edge lengths, a maximum 30-second budget and seed 42. The solver reserves a small timing margin.

If PowerShell blocks environment activation, run the environment's executable directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\streamlit.exe run app.py
```

## Run the same solver without the dashboard

```powershell
.\.venv\Scripts\python.exe benchmark.py path\to\your-instance.vrp
```

To produce the three-instance comparison table, run each instructor file in one CLI command (keep these files local):

```powershell
.\.venv\Scripts\python.exe benchmark.py Instance_1.vrp Instance_2.vrp Instance_3.vrp
```

Optional flags: `--time-limit 30` (capped at 30 seconds) and `--seed 42`. The CLI prints the objective, feasibility, runtime, best-solution discovery time and complete routes. Benchmark runs start from the supplied input each time; no previous result is loaded.

## How the method works

1. **Savings construction:** begin with one route per customer. Join route ends when the depot detour saved is large and the combined load fits the selected vehicle capacity.
2. **Route improvement:** reverse route sections (2-opt), move a customer between routes (relocate), and exchange customers (swap) when the move is feasible and shortens total distance.
3. **Escape moves:** seeded kicks remove a few stops and reinsert them at low-cost feasible positions. The best independently verified plan is retained.
4. **Independent check:** recalculate every edge from coordinates and verify customer coverage, IDs, depot legs, capacity and objective before the app labels a plan feasible.

For `EUC_2D`, each edge is `floor(sqrt(dx² + dy²) + 0.5)` and the route objective sums integer edges, including both depot legs. Routes do not use road distances, split deliveries or time windows.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests use small synthetic cases and do not include the instructor's input files. The benchmark CLI can run those files locally without bundling them in a public deployment.

## Publish to GitHub and Streamlit Community Cloud

1. Create a **public** GitHub repository for this source, then push the project files.
2. Confirm the repository does not contain `*.vrp`, `NOTE.md`, `.venv/`, `.streamlit/secrets.toml`, or private logs. `.gitignore` excludes these files.
3. In Streamlit Community Cloud, deploy the repository's `app.py` with `requirements.txt`.
4. Verify the deployed app using a compatible upload. It does not read local benchmark files or save uploaded files to disk.

This workspace currently has no Git repository or remote configured, so publication and a public URL have not been performed.
