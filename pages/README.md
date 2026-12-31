# GitHub Pages deployment

All 11 existing labs use a local HTTP server. GitHub Pages cannot run those servers. The static build keeps the existing HTML controls, specifications, Python domain classes and event/state views, wrapping the simulation in a Web Worker with a pinned, self-hosted Pyodide distribution. Local Python HTTP usage remains supported.

## Preview locally

From the repository root, with Python 3.10+ and Node.js 18+:

```sh
python -m unittest discover -s tests -v
npm ci --prefix pages --ignore-scripts --no-audit --no-fund
python pages/build.py
python pages/vendor_runtime.py
node pages/smoke.mjs
python -m http.server 8000 --directory _site
```

Open http://127.0.0.1:8000/. The build includes a catalog, each interactive lab, and its guide, architecture and FAQ. Markdown code blocks (including Mermaid sources) are displayed as code; the live component flow is shown in each lab.

The first lab load downloads roughly 14 MB of Python/WebAssembly runtime assets from the site, then the browser may cache them. Each tab gets an isolated in-memory model; reloading or resetting loses its state. There is no real multi-user backend, financial connection, database, or external browser API.

## Publication gate (OFF by default)

The repository was private when this deployment was prepared. Do not change visibility or enable publication until the owner approves making the site content public. The generated site contains the lab source code, specs, guide/architecture/FAQ text, the shared simulation harness and Pyodide runtime. Browser-executed code is public to visitors. The build does not copy Git history, environment files, tests, or the whole repository into the site.

After explicit owner approval:

1. Review the site output and any sensitive repository history. For a free GitHub account, a public repository is normally required to enable Pages. Eligible paid plans support Pages from private repositories; a public Pages website is still publicly accessible. Keep the repo private if your plan supports the desired setup.
2. In repository **Settings → Pages**, select **GitHub Actions** as the source.
3. In **Settings → Secrets and variables → Actions → Variables**, create the repository variable `PAGES_PUBLICATION_APPROVED` with value `true`. Restrict the `github-pages` environment to the main branch. Set this only after approval.
4. Merge the reviewed branch and run the workflow manually, or push to main. Future pushes to main deploy automatically while the variable is true.

Expected site: https://shishir-1995.github.io/system_design_ai/ (not yet published).

The workflow builds and tests on PRs but uploads/deploys only on main when the explicit flag is true. Disable the flag to stop further deployments; unpublish the existing Pages site separately to remove public access.

References: https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages and https://pyodide.org/en/0.27.7/usage/downloading-and-deploying.html.
