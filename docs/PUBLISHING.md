# Publish BoroughSignal on Kaggle and Hugging Face

## Kaggle sample and GPU notebook

1. Sign in to [Kaggle](https://www.kaggle.com/). Create a new dataset with the included `BoroughSignal-Project.zip`. Use the title **NYC Fleet GPS and ETA Dataset BoroughSignal** and the summary from `docs/SEO.md`. The data dictionary and file index describe what each file contains.
2. Create a notebook by importing `kaggle/BoroughSignal-Kaggle.ipynb`. Add the published dataset as input. Select a GPU accelerator. If you need Kaggle to fail the run when it cannot use CUDA, add `os.environ["BOROUGHSIGNAL_REQUIRE_CUDA"] = "1"` at the top of the setup cell after the imports. To run the Rust checks, enable internet or attach a Cargo cache and set `BOROUGHSIGNAL_RUN_RUST=1`.
3. Run all cells, check the final `verification.json` and save a version. Only quote CPU/CUDA timings after the notebook confirms the fitted booster ran on CUDA.
4. Publish the sample and notebook using your chosen visibility. Update the article and dataset URLs with the final published links.

The archive, file checksum list and notebook were tested locally. A signed-in Kaggle session is required to create a notebook run and verify the available accelerator.

## Hugging Face dataset and model

Create a dataset repository named `boroughsignal-nyc-fleet-gps-eta` and a model repository named `boroughsignal-nyc-eta`. Upload the following layout, with each card stored at `README.md` in its destination.

| Destination | From this project |
|---|---|
| Dataset README.md | `huggingface/dataset/README.md` |
| Dataset data/trips/ | `data/sample/trips/` |
| Dataset data/telemetry/ | `data/sample/telemetry/` |
| Dataset data/dataset-manifest.json | `data/sample/dataset-manifest.json` |
| Dataset geometry/ | `data/geometry/` |
| Dataset DATA-DICTIONARY.md | `docs/DATA-DICTIONARY.md` |
| Model README.md | `huggingface/model/README.md` |
| Model inference.py | `huggingface/model/inference.py` |
| Model JSON files | `model/*.json` |

Choose reuse terms for the new synthetic records and model and update the cards. Keep the NYC Open Data attribution next to the geometry. Hugging Face provides resumable large-folder upload through `hf upload-large-folder`. Upload the Parquet files directly with their folder hierarchy to enable dataset browsing.

- [Kaggle notebook documentation](https://www.kaggle.com/docs/notebooks)
- [Kaggle dataset documentation](https://www.kaggle.com/docs/datasets)
- [Hugging Face upload documentation](https://huggingface.co/docs/huggingface_hub/guides/upload)

## Full-size edition

Run the byte-target build from the project README on a host with sufficient disk capacity. The final manifest is the size to report. Attach the verified build as a separate Kaggle input and set the notebook variable `BOROUGHSIGNAL_DATA` to its folder. Keep the preview and its reported metrics accessible separately. For Hugging Face, use a new dataset revision or a clearly documented release configuration and preserve the original sample.
