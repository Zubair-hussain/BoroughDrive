# GitHub Actions workflows

`deploy-pages.yml` stages the standalone HTML, video and license notices with
`pipeline/build_site.py`, then publishes them to GitHub Pages on pushes to
`main` or a manual workflow run.

`publish-huggingface.yml` executes the benchmark notebook, saves the results as
an Actions artifact and publishes to the dataset and model using Hugging Face
Trusted Publishers restricted to this workflow on `main`.
