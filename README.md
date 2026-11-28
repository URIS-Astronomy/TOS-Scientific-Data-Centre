# TOS Scientific Data Centre — Cloud Edition
Touch The Outer Space | Windows and Android research dashboard

## Activate once
1. Repository Settings > Pages > Build and deployment > Source: GitHub Actions.
2. Android: install ntfy from https://ntfy.sh/ and subscribe to a new random 24–64 character topic using letters, numbers, underscores or hyphens. Allow notifications. ntfy.sh topics are publicly addressable; a random topic is not authentication. Never send private data.
3. Settings > Secrets and variables > Actions > New repository secret: NTFY_TOPIC. Set the exact topic without sharing it in chat or committing it.
4. Actions > TOS Cloud Scientific Monitor > Run workflow. Select test_push to send a labelled test message. Verify the collector and deployment jobs, source health, and actual phone delivery while the PC is off.
5. Use the HTTPS URL shown by Pages on both devices. Install as a web app via the browser if supported.

## Scope
- GCN circular index every 15 min; JWST/HST public release metadata hourly; NASA Exoplanet Archive and JPL close approach listings every six hours (target cadence).
- Baseline suppression, duplicate IDs, pending notification retry, public metadata search/filter and CSV/JSON export.
- Categories are heuristic, not AI determinations. Empty categories may have no supported data. A new record is not necessarily a discovery; CAD is a prediction.
- Only recent limited source windows are checked. Latest 5,000 records shown; state and metadata are public. No confidential research or credentials in the repository.
- This is a web app, not a native APK/EXE. No bundled generative AI or FITS laboratory. No guaranteed realtime coverage.
- Free-tier quotas and GitHub scheduling restrictions apply. Source errors and stale status are displayed; verify official records. Delivery may duplicate if the push succeeds but persistence fails.
- Unit tests are executed by the workflow; successful deployment and handset delivery must be verified separately.

## Official documentation
- https://gcn.nasa.gov/circulars/
- https://mast.stsci.edu/api/v0/
- https://exoplanetarchive.ipac.caltech.edu/
- https://ssd-api.jpl.nasa.gov/doc/cad.html
- https://docs.ntfy.sh/publish/
- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
