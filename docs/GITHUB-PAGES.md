# Deploy the BoroughDrive HTML demo

This project includes a GitHub Actions workflow that publishes the standalone
`BoroughSignal-Demo.html` file to GitHub Pages. No build tools or backend are
needed for the hosted replay.

## Upload and enable deployment

1. Create a GitHub repository, for example `boroughsignal`. A public repository
   is the simplest option for free GitHub Pages hosting.
2. Upload the **contents** of `BoroughSignal-Project` to the repository's `main`
   branch. The HTML file must be at the repository root, alongside `README.md`.
   Keep `.github/workflows/deploy-pages.yml` at that exact path. If using the
   browser uploader, check that the hidden `.github` folder was included; you
   can also create that workflow file using GitHub's **Add file > Create new file**.
3. Open **Settings > Pages**. Under **Build and deployment**, set **Source** to
   **GitHub Actions**.
4. Open **Actions > Deploy HTML demo to GitHub Pages > Run workflow**, select
   `main`, and run it. This also handles an initial push that happened before
   Pages was enabled.
5. After the run succeeds, open the website link in the deployment summary or
   **Settings > Pages**.

The usual project URL is `https://YOUR-USERNAME.github.io/boroughsignal/`.
Replace the username and repository name with your own. Both the root URL and
`https://YOUR-USERNAME.github.io/boroughsignal/BoroughSignal-Demo.html` open the demo.

## What the workflow does

The workflow stages the website with `python3 pipeline/build_site.py --out _site`. It copies the HTML into that temporary directory as `index.html`
and `BoroughSignal-Demo.html`, then uploads and deploys that directory using
GitHub's Pages actions. The original HTML stays in its existing location.
The `pipeline/build_site.py` helper also includes `watch.html`, the video, its poster, WebVTT captions and license notices in the Pages artifact.

The standalone HTML embeds its styles, scripts, Three.js modules and replay
data. The Rust service, Python pipeline and training datasets are not required
to host it. GitHub Pages serves static files; it does not run the Rust API.
The demo replays simulated trips rather than live fleet data.

## Update the demo

Commit a changed `BoroughSignal-Demo.html` to `main`. The workflow redeploys
automatically. You can also use **Run workflow** to publish again manually.
If your publishing branch has another name, update both `branches: [main]`
and the job's `refs/heads/main` condition in the workflow.

## Troubleshooting

- **Workflow missing:** confirm `.github/workflows/deploy-pages.yml` is present
  on the default branch and Actions is enabled for the repository.
- **Pages configuration error:** select **GitHub Actions** in **Settings > Pages**,
  then rerun the workflow. Check that your account plan supports Pages for the
  repository visibility you selected.
- **404:** wait for a successful deployment, then use the exact link shown in
  **Settings > Pages**. Check that you uploaded the project contents rather than
  an extra enclosing `BoroughSignal-Project` folder.
- **Deployment waiting:** review any approval requirements configured on the
  repository's `github-pages` environment.

## Explanation you can reuse

> BoroughDrive is an interactive NYC fleet simulation demo with Traffic, City,
> and Route views. It combines real street geometry with simulated trips and
> ETA estimates. The self-contained HTML is published with GitHub Pages through
> an automated GitHub Actions workflow. Updating the HTML on the main branch
> publishes the latest version of the demo.

Setup reference: [GitHub's custom Pages workflow documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

## This repository

- Source: https://github.com/Zubair-hussain/BoroughDrive
- Demo: https://zubair-hussain.github.io/BoroughDrive/
- Video player: https://zubair-hussain.github.io/BoroughDrive/watch.html

The README video cover and play link open the hosted player. It supports
playback controls, seeking and English descriptions. A Markdown renderer is
not required to preserve video tags. The original MP4 remains linked as a fallback.
A native inline GitHub video requires an uploaded GitHub attachment URL.

To update browser source and stage a local preview:

```bash
python -m pipeline.standalone --out BoroughSignal-Demo.html
python pipeline/build_site.py --out work/site-preview
python -m http.server 8787 --directory work/site-preview
```

Use a new output directory for each build. Open `/` and `/watch.html` at
`http://127.0.0.1:8787` to check the demo and video before committing.
Media, player, license and site-builder changes also trigger deployment.
For GitLab, see [GITLAB.md](GITLAB.md). For the full file guide, see [README.md](README.md).
