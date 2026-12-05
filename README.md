# End-to-End Insurance Risk Analytics

## Project goal

Explore South African auto-insurance policy and claim data, identify risk
patterns, and build models that can support risk-based pricing.

## Data

The course dataset covers insurance policies, clients, vehicles, premiums,
and claims. The dataset will be versioned with DVC as part of the project.
Do not add raw dataset files directly to Git.

## Key measures

- **Loss ratio:** `TotalClaims / TotalPremium`
- **Margin:** `TotalPremium - TotalClaims`
- **Claim frequency:** share of policies with at least one claim
- **Claim severity:** average claim amount among policies with a claim

Handle policies with zero premium carefully when calculating loss ratio.

## Project structure

```text
.github/workflows/ci.yml   GitHub Actions checks
src/                       Reusable Python code
tests/                     Automated tests
notebooks/                 Analysis and modeling notebooks
data/                      Dataset files managed with DVC
reports/                   Project findings and recommendations
```

## Set up on Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-dev.txt
```

## Run quality checks

```powershell
python -m ruff check .
python -m pytest -q
```

## Day 2: load and profile the dataset

Download the course dataset from the assignment handout and extract the CSV
or text file into `data/`. The loader detects common delimiters, including
comma-separated CSV and pipe-separated text. It checks the core schema and
parses the month and financial columns without imputing or removing values.

Open `notebooks/01_eda.ipynb` and run the cells from top to bottom. Do not add
the raw dataset to Git; the project will track it with DVC in Task 2.

## Project status

Day 1: repository setup and continuous integration.
