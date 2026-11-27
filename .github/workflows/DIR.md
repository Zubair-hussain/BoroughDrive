# GitHub Actions workflows

`deploy-pages.yml` stages the standalone HTML, video and license notices with
`pipeline/build_site.py`, then publishes them to GitHub Pages on pushes to
`main` or a manual workflow run.
