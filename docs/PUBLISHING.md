# Publishing BoroughDrive

## Prepare the upload folders

Keep the downloaded ZIP accessible while working in its extracted project folder. Run:

```bash
python -m pipeline.stage_publishing --archive /path/to/BoroughSignal-Project.zip --out ./work/publish
```

The command creates a fresh staging folder. It copies local assets and preserves the Parquet shard bytes. It never signs in or publishes.

## Kaggle dataset and notebook

1. Create a dataset from the files in `work/publish/Kaggle/Dataset/`. Keep the exact name `BoroughSignal-Project.zip` for the notebook and upload the four directly discoverable Parquet shards. The direct shards contain the same sample rows as the archive. Use either set for analysis to avoid double counting.
2. Use the title **NYC Synthetic Fleet GPS and ETA Dataset** and paste `Kaggle/Listing/DATA-CARD.md` into the listing. Use its subtitle, source attribution and relevant tags available in the picker. Select **CC BY 4.0** for the original synthetic records. Include `LICENSE-DATA.md` and `LICENSE-CC-BY-4.0.txt` with the upload. Preserve NYC Open Data attribution and the upstream Three.js MIT notice in the archive.
3. Import `Kaggle/Notebook/BoroughSignal-Kaggle.ipynb` and attach the dataset as input. Run the CPU cells. Read `verification.json` before quoting results. For an optional GPU comparison, choose a compatible NVIDIA accelerator and XGBoost runtime. Set `BOROUGHSIGNAL_REQUIRE_CUDA=1` when you want a missing CUDA run to fail verification. Rust checks require a Cargo toolchain and the project dependencies.
4. Link the published notebook from the dataset description. In the notebook intro, link back to the dataset, model card and portfolio case study after their URLs are live.

The release and CPU notebook were verified locally. A hosted Kaggle run and CUDA results are pending. [Kaggle datasets documentation](https://www.kaggle.com/docs/datasets) · [Kaggle notebooks documentation](https://www.kaggle.com/docs/notebooks)

## Hugging Face dataset and model

BoroughDrive uses [zubairH123/boroughdrive-nyc-fleet-gps-eta](https://huggingface.co/datasets/zubairH123/boroughdrive-nyc-fleet-gps-eta) for the dataset and [zubairH123/boroughdrive-nyc-eta](https://huggingface.co/zubairH123/boroughdrive-nyc-eta) for the model. Upload the contents of the two staged folders to their corresponding repositories. The cards include these real repository IDs and links to the live demo.

| Staged folder | Contents |
|---|---|
| `HuggingFace/Dataset/` | Dataset card at root `README.md`, data dictionary, original Parquet paths, manifest and NYC geometry |
| `HuggingFace/Model/` | Model card at root `README.md`, portable model JSON, evaluation, parity fixtures and inference script |

The dataset card configures separate `trips` and `telemetry` views, each with a physical `sample` split. The trip table's `split` column identifies chronological train, validation and test membership. Confirm both configs load in the dataset viewer after upload. The published cards use the actual namespace and link to one another. On the model page, run the provided Python inference command from the staged folder and keep the simulation evaluation context next to its results.

The original synthetic records and model use **CC BY 4.0**, credited to Syed Zubair Hussain Shah. The cards declare `cc-by-4.0` and retain the street data attribution. Staged uploads include the software license, dataset scope and full Creative Commons license. [Hugging Face dataset cards](https://huggingface.co/docs/hub/datasets-cards) · [Hugging Face manual dataset configuration](https://huggingface.co/docs/hub/datasets-manual-configuration) · [Hugging Face model cards](https://huggingface.co/docs/hub/model-cards)

## Portfolio

Use `docs/PORTFOLIO.md` for the project copy, title, search description, image alt text and contact CTA. The staged `Portfolio/` folder includes the HTML demo, cover, silent MP4, and VTT captions for the project page. Test the actual demo and video links after deploying. Link the project from the main portfolio so visitors can reach it.

## Full-size edition

Run the byte-target build from the project README on a host with sufficient disk capacity. Report the actual bytes and rows from the resulting manifest. Attach the verified full build as a separate Kaggle input and point `BOROUGHSIGNAL_DATA` at it. Keep the preview and its metrics separately accessible on both platforms.

## GitHub and GitLab website

The [GitHub Pages guide](GITHUB-PAGES.md) and [GitLab guide](GITLAB.md) explain deployment of the standalone HTML and video. See the [complete documentation and file guide](README.md).
