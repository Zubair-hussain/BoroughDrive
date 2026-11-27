# GitLab source and Pages deployment

The root `.gitlab-ci.yml` publishes the same standalone demo and captioned
video as GitHub Pages. The source remains portable between both hosts.

## Add this repository to GitLab

1. Create an empty GitLab project named `BoroughDrive`. Do not initialize it
   with a README if you want to push this existing history directly.
2. Copy the HTTPS or SSH clone URL from **Code** in your new GitLab project.
3. From this project folder, run:

   ```bash
   git remote add gitlab YOUR-GITLAB-CLONE-URL
   git push -u gitlab main
   ```

4. Sign in using your GitLab credentials or an SSH key when requested. GitHub
   credentials do not grant access to GitLab.
5. Open **Build > Pipelines** and wait for `deploy-pages` to succeed. A runner
   must be available for the project. Then open **Deploy > Pages** and use the
   URL GitLab actually displays; Pages may use a unique domain.

If you prefer GitLab's GitHub import feature, import
`https://github.com/Zubair-hussain/BoroughDrive` into your own namespace.

## Deployment behavior

The job runs on the project's default branch. It uses Python's standard
library to copy the standalone HTML to `public/index.html`, preserves the
original HTML URL, and includes `watch.html`, the video, captions and license
notices. The `pages.publish: public` setting tells GitLab which directory to
serve. No Python packages, npm build, Rust backend or external map API are
needed to publish the website.

To update both hosts after a local commit:

```bash
git push origin main
git push gitlab main
```

The original file-by-file history is preserved. No GitLab URL is assumed in
this repository; use the clone URL of a project you own.

Reference: [GitLab Pages for plain HTML](https://docs.gitlab.com/user/project/pages/introduction/).
