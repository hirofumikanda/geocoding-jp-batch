# Copilot Instructions for geocoding-jp-batch

This project is a batch geocoding tool using the geocoding.jp API, written in Python. It reads addresses from a text file and outputs geocoded results to CSV.

## Project Structure
- `geocoding_jp_batch.py`: Main script. Handles CLI, file I/O, API requests, caching, and CSV output.
- `address_list.txt`: Input file. One address per line (UTF-8, `#` and blank lines ignored).
- `geocoded.csv`: Output file. Contains geocoding results.
- `README.md`: Usage, options, and example data.

## Key Workflows
- **Run geocoding:**
  ```bash
  python geocoding_jp_batch.py -i address_list.txt -o geocoded.csv
  ```
  - Use `--no-header` to omit CSV header.
  - Use `--sleep <sec>` to set request interval (default: 1.2s).
- **Install dependencies:**
  ```bash
  pip install requests
  ```

## Implementation Patterns
- **API Integration:**
  - Uses `requests` to call geocoding.jp API with custom User-Agent.
  - Handles XML parsing and error cases robustly.
  - Retries with exponential backoff on failure (up to 3 times).
- **Caching:**
  - In-memory cache avoids duplicate API calls for the same address during a run.
- **Input/Output:**
  - Input: UTF-8 text, one address per line, `#` and blank lines skipped.
  - Output: CSV with columns: `address`, `lon`, `lat`, `status`, `message`.
- **Error Handling:**
  - Status and message columns record API or parsing errors.

## Conventions
- No external config files; all options via CLI.
- No test suite or build system; script is run directly.
- No logging framework; progress and errors are printed to stdout/stderr.

## Examples
- See `README.md` for sample input/output and CLI usage.

---

**For AI agents:**
- Focus on robust file I/O, error handling, and API interaction.
- Preserve CLI interface and CSV schema when extending functionality.
- Document any new dependencies or workflow changes in `README.md`.
