# Hugging Face source cards

Templates and helpers for separate dataset and model repositories.

`build_benchmark.py` generates `notebook.ipynb`; the GitHub workflow executes
it and publishes saved outputs. `benchmark-requirements.txt` lists dependencies.
`prepare_hub.py` stages cards, data, model, artwork and reports. `publish_hub.py`
uploads changed files individually using repository-scoped OIDC credentials.
See [the full guide](../docs/HUGGINGFACE.md).

Build the platform-specific upload folders by following ../docs/PUBLISHING.md. The platform README files must sit at the roots of their corresponding repositories.
