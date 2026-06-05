# Repository Guidelines

## Project Structure and Module Organization
- `advanced_face_search.py` and `theface.py` are the main entry points for the face search workflow.
- `install.py` bootstraps dependencies and creates runtime directories.
- `requirements.txt` lists Python dependencies; `API_KEYS_GUIDE.md` documents key setup.
- Runtime data is created under `data/`, `cache/`, `temp/`, and `results/` (including per-search folders).
- Sample inputs are expected in `test_reference/` and `test_database/` once created.
- Optional configuration files include `config.json`, `api_config.ini`, and `proxy.txt`.

## Build, Test, and Development Commands
- `python install.py` installs dependencies, creates folders, and writes a starter `config.json`.
- `pip install -r requirements.txt` is the manual dependency install path.
- `python advanced_face_search.py` runs the primary interactive program.
- `python theface.py` runs the alternative entry point with the same core features.
- `python create_api_config.py` generates an `api_config.ini` template for API keys.

## Coding Style and Naming Conventions
- Use 4 spaces for indentation and keep line lengths reasonable.
- Prefer `snake_case` for functions and variables, `PascalCase` for classes, and `UPPER_CASE` for constants.
- Keep docstrings short and focused on behavior rather than repeating the code.
- Store paths with `pathlib.Path` when expanding the file system footprint.

## Testing Guidelines
- No automated test suite is present.
- Use a manual smoke test: place a reference image in `test_reference/`, sample images in `test_database/`, and run `python advanced_face_search.py`.
- Confirm outputs are written under `results/` and that the database in `data/face_search.db` updates.

## Commit and Pull Request Guidelines
- This repository is not a Git checkout, so no commit history is available.
- Use short, imperative commit messages (example: `Add proxy support for web fetch`).
- In pull requests, describe the search mode used, include repro steps, and note any API key requirements without committing secrets.

## Security and Configuration Tips
- Never commit API keys; keep them in `config.json` or `api_config.ini` locally.
- If using proxies, document the expected format in `proxy.txt` and keep credentials out of version control.
- Verify that any web or social media searches comply with platform terms.