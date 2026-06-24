# ScanSci PDF Extraction Notes

## Installation

ScanSci PDF was globally installed for the available Python 3.12 runtime:

```text
py -3.12 -m pip install --upgrade "scansci-pdf[cloakbrowser,instsci]"
```

Validation:

```text
scansci-pdf check
```

All required dependencies reported OK: requests, bs4, mcp, typer, uvicorn, SOCKS support, pycryptodome, and cloakbrowser.

Browser validation:

```text
scansci-pdf browser-status
scansci-pdf browser-doctor
```

CloakBrowser was available; the browser doctor selected the ScanSci PDF browser integration and also detected system Chrome.

## Coverage Audit

Input:

```text
scansci/nearest_neighbor_dois.txt
```

Command:

```text
scansci-pdf coverage scansci/nearest_neighbor_dois.txt --json-output scansci/coverage_report.json
```

Result:

```text
total DOI count = 15
routed DOI count = 15
IEEE = 11/11 routed
Springer = 2/2 routed
Wiley = 1/1 routed
Elsevier = 1/1 routed
```

The JSON report is stored at `scansci/coverage_report.json`.

## PDF Download Attempt

Command family:

```text
scansci-pdf get <doi> --output scansci/downloads
```

Tested DOI examples included:

```text
10.1109/tmc.2024.3475428
10.1109/access.2020.2984043
10.1016/j.adhoc.2014.07.014
10.1007/978-3-540-79549-0_7
```

The download attempt exceeded the non-interactive timeout and left publisher/browser processes active. The processes were stopped. No stable PDF corpus was produced for page-level extraction.

## Workflow Boundary

ScanSci PDF was attempted and validated as installed. PDF content extraction was not available in this non-interactive run because publisher/browser download did not complete within the timeout. The baseline table therefore uses fallback DOI metadata, publisher metadata, Semantic Scholar metadata where reachable, Crossref metadata, and prior local literature-map context. Page-level quotations are not claimed.
