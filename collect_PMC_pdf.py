import io
import tarfile
import requests
import pandas as pd
import xml.etree.ElementTree as ET
import time
from pathlib import Path

def find_pmc_PDF(pmc_id:str, pubmed_id: str, folder_ext: str):
    
    if pmc_id is None or pd.isna(pmc_id) or pmc_id == "None":
        #print(f"No PMC id found for {pubmed_id} pubmed id")
        return 0
    output_dir = Path(f"Output_{folder_ext}/pmc_pdfs")
    output_dir.mkdir(exist_ok=True)
    api_url = f"https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id={pmc_id}"
    r = requests.get(api_url, timeout=30)
    root = ET.fromstring(r.content)

    link_elem = root.find(".//link[@format='tgz']")
    if link_elem is None:
        #print(f"No link found for {pubmed_id} pubmed id")
        return 0

    http_url = link_elem.attrib["href"].replace("ftp://", "https://")
    #print(f"Downloading {pmc_id} package from {http_url} ...")

    r = requests.get(http_url, timeout=60)
    if r.status_code != 200:
        #print(f"Failed to download {pubmed_id} pubmed_id")
        return 0

    # Load tar.gz into memory
    tar_bytes = io.BytesIO(r.content)

    with tarfile.open(fileobj=tar_bytes, mode="r:gz") as tar:
        pdf_member = next(
            (m for m in tar.getmembers() if m.name.lower().endswith(".pdf")),
            None,)

        if pdf_member is None:
            #print(f"No PDF found inside {pubmed_id} pubmed_id package")
            return 0

        pdf_path = output_dir / f"{pubmed_id}.pdf"
        with tar.extractfile(pdf_member) as pdf_file:
            pdf_path.write_bytes(pdf_file.read())

        #print(f"Saved PDF as {pdf_path.name}")
        
    return 1
    
def collect_all_pmc(folder_ext: str):
  test_df = pd.read_csv(f"Output_{folder_ext}/new_papers_labeled.csv")
  test_df = test_df[test_df['predictions']==1].copy()
  if len(test_df) == 0:
    print("No papers found for manual validation.")
    return
  test_df['PDF_downloaded'] = 'No'
  count = 0
  for i in test_df.index:
    flag = find_pmc_PDF(test_df['pmcid'][i], test_df['pmid'][i], folder_ext)
    if flag == 1:
      count = count + 1
      test_df['PDF_downloaded'][i] = "Yes"
      
    time.sleep(0.34)
  test_df.sort_values(by=['class_1_probability'], ascending=False, inplace=True, ignore_index=True)
  test_df.to_csv(f"Output_{folder_ext}/papers_for_manual_validation.csv", index = False)
  print(f"{count} PDFs out of {len(test_df)} positive papers found for manual validation.")
  return
