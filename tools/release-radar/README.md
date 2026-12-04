# Release Radar

Get one read-only view of recent GitHub Actions results across Lantern Comms, the OPERA Cloud community skill, and Crosscheck. Each row links to the run, so you can verify a failure before chasing an old notification.

## Run it

From this directory with Python 3.10 or later:

```sh
python release_radar.py
python release_radar.py austugal/lantern:main austugal/crosscheck:main --json
python -m unittest -v
```

The tool sends one read-only request per repo to [GitHub's public workflow-runs API](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-repository). It keeps the most recent run per workflow among the latest 50 returned runs on the requested branch. It does not need your GitHub token, modify branches, trigger CI, or send messages. It can only report on public repositories. A workflow not shown is not a pass, and a passing run does not mean later commits are green: check the listed SHA and time.

Use `OWNER/REPO:BRANCH` for repositories that do not use `main`. GitHub's unauthenticated API rate limits apply. An inaccessible repository is shown as an error while the remaining repositories are still checked.

Support: open an issue in [austugal/austugal](https://github.com/austugal/austugal/issues) with the repository, branch, and error message. Do not include any credentials.
