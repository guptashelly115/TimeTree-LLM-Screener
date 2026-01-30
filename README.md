# TimeTree-LLM-Screener

TimeTree-LLM-Screener is a Docker-based pipeline for identifying TimeTree-related publications from PubMed using keyword-based retrieval and a custom fine-tuned LLaMA model for automated screening. The pipeline retrieves publication metadata, preprocesses it, performs LLM inference to classify relevance, and downloads full-text PDFs from PMC when available.

---

## Project Workflow

The pipeline runs end-to-end in the following steps:

1. **PubMed Querying**

   * PubMed is queried using predefined TimeTree-related search terms. Queries are defined in a dedicated file and can be easily modified.

2. **Metadata Preprocessing**

   * Retrieved publication metadata is cleaned and formatted for model inference.

3. **LLM-Based Screening**

   * A custom fine-tuned LLM model (LLaMA 3.1 8B) predicts whether each paper is relevant. Model training and fine-tuning are handled in a separate project and are not included here.

4. **Result Storage**

   * All papers along with predicted labels are saved to an output file.

5. **PMC Check and PDF Download**

   * Papers classified as positive are checked for availability in PubMed Central (PMC). If available, the corresponding PDF is downloaded and stored locally.

All steps are executed inside Docker to ensure reproducibility.

---

## Repository Structure

```
.
├── docker/                 # Dockerfiles and configuration
├── queries/                # PubMed query definitions
├── preprocessing/          # Metadata preprocessing scripts
├── inference/              # LLaMA inference code
├── outputs/                # Prediction results and metadata
├── pdfs/                   # Downloaded PMC PDFs
├── TTfinder_on.sh          # Run the full pipeline
├── TTfinder_off.sh         # Stop containers and clean up
└── README.md
```

---

## Requirements

* Docker
* Bash-compatible shell
* Internet connection (for PubMed and PMC access)

---

## Running the Pipeline

To execute the full workflow, run:

```bash
./TTfinder_on.sh
```

This script will:

* Build and start the Docker environment
* Run PubMed metadata retrieval
* Preprocess the data
* Perform LLaMA-based inference
* Save predictions
* Download PDFs for eligible PMC papers

---

## Stopping and Cleaning Up

After the pipeline completes, stop and remove Docker containers by running:

```bash
./TTfinder_off.sh
```

---

## Configuration

* PubMed queries can be edited in the `queries/` directory.
* Output files and downloaded PDFs are stored locally for downstream analysis.
* The LLaMA model must be provided externally.

---

## Notes

* The fine-tuned LLaMA model is not included in this repository.
* Ensure compliance with NCBI and PMC usage policies when querying and downloading content.
* This repository focuses on automated screening and does not perform full-text analysis beyond PDF retrieval.

---

## Disclaimer

This tool is intended for research and literature screening purposes only.

---


