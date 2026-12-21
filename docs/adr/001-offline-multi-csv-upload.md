# ADR-001: Offline-First Multi-CSV Upload Architecture

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related Issue:** `#3`

## Context
Longitudinal analyzes highly sensitive personal health, biomarker, nutrition, training, and habit logs. Users track this data across many different tools (spreadsheets, wearables, mobile health apps), and want ironclad privacy guarantees—ideally verifiable by disconnecting from the internet completely before loading any personal files.

## Decision
The browser application ingests user data exclusively through **local multi-file CSV uploads with clear headers** via the standard browser File API:
1. Users load the static website once (caching UI assets and quantized local LLM weights in browser storage).
2. Users can **disconnect from the internet completely** before selecting or dragging multiple CSV files into the tab.
3. All CSV parsing, DuckDB-Wasm table loading, SQL execution, and local LLM inference execute strictly inside the local browser sandbox with zero outbound network requests.
4. A bundled pack of 100% synthetic CSVs is shipped alongside the static app for instant, zero-upload demos and automated Playwright zero-network tests.

## Consequences
### Positive
- **Verifiable zero-exfiltration privacy:** Privacy does not rely on trusting a privacy policy—users and automated CI tests can literally disable network connectivity after page load and verify full functionality.
- **Zero backend cost and zero auth friction:** No servers, no cloud storage, no API keys, and no account credentials to manage or secure.
- **Universal data-source compatibility:** CSV with clear headers is the lowest-common-denominator export across spreadsheets, Apple Health converters, Garmin Connect, Google Health / Health Connect exports, and custom logs—positioning cleanly for Stages 1, 2, and 3.

### Trade-Offs
- Users must export their trackers to CSV rather than receiving automatic live background syncs.
- Browser-side normalizers must handle real-world CSV export quirks (transposed date columns, unit strings, multi-row headers, mixed date formats) deterministically or via staged LLM schema mapping.
