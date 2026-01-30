import warnings
from pandas.errors import SettingWithCopyWarning
warnings.filterwarnings("ignore", category=SettingWithCopyWarning)
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

import os
import sys
import argparse
import traceback
from datetime import datetime
import sys
# ------------------------
# ENVIRONMENT SETUP
# ------------------------
os.environ["WANDB_DISABLED"] = "true"
os.environ["TQDM_DISABLE"] = "1"
try:
    import torch
except Exception:
    print("[ERROR] Failed to import torch")
    traceback.print_exc()
    sys.exit(1)

# ------------------------
# LOCAL IMPORTS
# ------------------------
try:
    from collect_from_pubmed import collect_data
except Exception:
    print("[ERROR] Failed to import collect_data from collect_from_pubmed.py")
    traceback.print_exc()
    sys.exit(1)

try:
    from prepare_data_for_model import prepare_data
except Exception:
    print("[ERROR] Failed to import prepare_data from prepare_data_for_model.py")
    traceback.print_exc()
    sys.exit(1)

try:
    from collect_PMC_pdf import collect_all_pmc
except Exception:
    print("[ERROR] Failed to import collect_all_pmc from collect_PMC_pdf.py")
    traceback.print_exc()
    sys.exit(1)

try:
    from run_classification import run_llama
except Exception:
    print("[ERROR] Failed to import run_llama from run_classification.py")
    traceback.print_exc()
    sys.exit(1)


# ------------------------
# ARGUMENT PARSING
# ------------------------
def parse_args():
    parser = argparse.ArgumentParser(
        description="PubMed → preprocessing → LLaMA → PMC pipeline"
    )

    parser.add_argument(
        "--queries",
        type=str,
        default="queries.txt",
        help="Path to queries.txt file"
    )
    today = datetime.today()
    parser.add_argument(
        "--output-ext",
        type=str,
        default= f"{today.month}_{today.day}_{today.year}",
        help="Prefix for output folder (default: today's month_day_year)"
    )
    
    parser.add_argument(
        "--max-days",
        type=int,
        default=180,
        help="Optional Number of days in the past"
    )

    parser.add_argument(
        "--skip-collect",
        action="store_true",
        help="Skip PubMed data collection and use existing data"
    )

    return parser.parse_args()


# ------------------------
# MAIN PIPELINE
# ------------------------
def main():
    args = parse_args()
    print(args)
    if not os.path.isfile(args.queries):
        print(f"[ERROR] Queries file not found: {args.queries}")
        sys.exit(1)
        
    folder_ext = args.output_ext  
    output_folder = f"Output_{folder_ext}"

    print(f"[INFO] Output folder: {output_folder}\n")

    total_found = 0

    # ------------------------
    # STEP 1: COLLECT DATA (OPTIONAL)
    # ------------------------
    if args.skip_collect:
        print("[INFO] Skipping data collection (using existing data)")
        total_found = 1  # allow pipeline to continue
    else:
        try:
            with open(args.queries, "r") as file:
                queries = [q.strip() for q in file.readlines() if q.strip()]

            if not queries:
                print("[ERROR] Queries file is empty")
                sys.exit(1)

            for q in queries:
                try:
                    found = collect_data(q, folder_ext, args.max_days)

                    total_found += found
                    print(f"[INFO] Query '{q}' → {found} papers")

                except Exception:
                    print(f"[ERROR] Failed collecting data for query: '{q}'")
                    traceback.print_exc()

        except Exception:
            print("[ERROR] Failed reading queries file")
            traceback.print_exc()
            sys.exit(1)

    print(f"\n[INFO] Total papers available: {total_found}")

    if total_found <= 0:
        print("[INFO] No data available. Exiting.")
        sys.exit(0)

    # ------------------------
    # STEP 2: PREPROCESSING
    # ------------------------
    try:
        prepare_data(folder_ext)
        print("[INFO] Preprocessing completed")
    except Exception:
        print("[ERROR] Preprocessing failed")
        traceback.print_exc()
        sys.exit(1)

    # ------------------------
    # STEP 3: LLaMA CLASSIFICATION
    # ------------------------
    try:
        message = run_llama(folder_ext)
        print(f"[INFO] LLaMA result: {message}")
    except Exception:
        print("[ERROR] LLaMA classification failed")
        traceback.print_exc()
        sys.exit(1)

    # ------------------------
    # STEP 4: PMC COLLECTION
    # ------------------------
    if message == "Labeled data saved.":
        try:
            collect_all_pmc(folder_ext)
            print("[INFO] PMC PDFs collected")
        except Exception:
            print("[ERROR] PMC collection failed")
            traceback.print_exc()
            sys.exit(1)

    print("\n[INFO] Pipeline finished successfully!")

if __name__ == "__main__":
    main()

