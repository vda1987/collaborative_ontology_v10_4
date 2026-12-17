# V10.4 — collaborative workspace setup

1. Prefer a separate GitHub repository for project data so publication does not redeploy the application. Create `shared_projects/` with a README.md or .gitkeep and commit it on the target branch. A folder in the app repository also works, but commits may trigger app refreshes or restarts.
2. In GitHub create a fine-grained personal access token restricted to the data repository, with **Contents: Read and write** permission. Respect organization approval and branch protection rules. Use an expiration and rotate it. Never send it to users or commit it to GitHub.
3. In Streamlit Community Cloud open the app settings / Secrets and paste the following with your actual values:

```toml
[github_projects]
repository = "OWNER/REPOSITORY"
branch = "main"
folder = "shared_projects"
token = "YOUR_FINE_GRAINED_TOKEN"
allow_publish = true
```

For local testing, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, fill in the values, and run `python -m streamlit run app.py` from this folder. Without secrets, local projects and exploration still work. Set `allow_publish = false` for read-only access. Public repository reading can work without a token (subject to API rate limits).

**Access policy:** the token stays server-side; everyone able to use the Streamlit app can read the configured library and, if enabled, publish using the same service credential. Author is self-reported, not authenticated. Restrict app access to trusted participants before enabling write or private repository access; a public app is not a private project library. No deletion, overwriting, or arbitrary path editing is provided. GitHub commits identify the token owner, not necessarily the actual researcher. GitHub permissions are repository-level, not folder-level. Do not put sensitive data into a public repository.

## User workflow
- Projects → New empty project: use Create new node type first, then add instances and relations.
- Projects → Open local project: choose TTL or OWL/RDF file; existing layer annotations are retained.
- Projects → Shared GitHub projects → Refresh shared projects → select a version → Open shared version.
- In Integration canvas & editor, enter project title, your author name, and description in Project details and shared publication. Apply any pending node/edge form edits and integrate staged imports first. Inside the floating editor click **Publish current project to GitHub** and confirm. The browser sends the current merged RDF and layout; Python validates it and creates a new timestamped TTL with a random suffix. Each publication is a new commit and file, with parent filename recorded if opened from the library. Nothing is overwritten. On successful publication a filename and commit prefix appear. If the result is uncertain, refresh the library before retrying; retries can create duplicate versions but cannot overwrite old ones.
- Download complete merged TTL remains a local backup. Export clean ontology (last checkpoint) removes editor visual/project metadata but retains RDF and layer provenance; checkpoint first for live changes. Shared projects have a 16 MiB file limit, plus existing working node/edge/triple limits. Flat directory listing is limited by the GitHub Contents API (up to 1,000 entries). No automatic simultaneous merging or authentication by individual researcher is implemented.

## Persistence and limitations
Complete TTL stores source layers, node styles, positions, visible/hidden layers, camera zoom/pan, and a visual edge style snapshot. Edge styles are matched by endpoints and predicate on reload; ambiguous parallel edges or transformed OWL projections may not restore styles exactly. When importing extra files, the existing canvas layout takes precedence; new nodes may need positioning. A project can be opened in older versions or other RDF tools, but they need not interpret visual metadata. Local exports include layout but title/author/description are updated on publication. Existing V10.3 files without layout use automatic layout. No live browser or live GitHub test was possible in the build environment. Test with a disposable data repository before production; see TEST_RESULTS_V10_4.txt.
