
import requests
import xml.etree.ElementTree as ET
import json
import time
from itertools import islice
from pathlib import Path

def chunked(iterable, size):
    """Yield lists of up to `size` items from any iterable (incl. generators)."""
    it = iter(iterable)
    while True:
        chunk = list(islice(it, size))
        if not chunk:
            break
        yield chunk

# -----------------------------------------------------
# ESEARCH streaming (use retstart)
# -----------------------------------------------------

def stream_pubmed_pmids(term, max_days=30, batch_size=50000):
    """
    Streams PMIDs from PubMed using retstart to avoid memory overflow.
    """
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"

    retstart = 0
    total = None

    while True:
        params = {
            "db": "pubmed",
            "term": term,
            "reldate": max_days,      # last 6 months
            "datetype": "pdat",  # publication date
            "retmode": "xml",
            "retstart": retstart,
            "retmax": batch_size
        }

        resp = requests.get(base_url, params=params)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)

        if total is None:
            total = int(root.findtext(".//Count"))

        pmids = [elem.text for elem in root.findall(".//Id")]

        if not pmids:
            break

        for pmid in pmids:
            yield pmid

        retstart += batch_size

        if retstart >= total:
            break


# -----------------------------------------------------
# Chunking utility
# -----------------------------------------------------

def chunk_list(lst, size):
    for i in range(0, len(lst), size):
        yield lst[i:i + size]


# -----------------------------------------------------
# EFETCH metadata streamer
# -----------------------------------------------------


def fetch_pubmed_metadata_stream(pmids, outfile, delay=0.34):
    """
    Stream metadata from PubMed and write each record to JSONL.
    `pmids` can be a list OR a generator.
    """
    pmid_file = Path("already_checked_pmids.txt")
    counter = 0
    # Load existing PMIDs
    if pmid_file.exists():
        with open(pmid_file, "r") as f:
            pmid_set = set(line.strip() for line in f)
    else:
        pmid_set = set()

    with open(outfile, "a", encoding="utf-8") as f:

        for chunk in chunked(pmids, 200):  # <-- generator-safe
            id_string = ",".join(map(str, chunk))

            url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
            params = {
                "db": "pubmed",
                "id": id_string,
                "retmode": "xml"
            }

            resp = requests.get(url, params=params)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)

            for art in root.findall(".//PubmedArticle"):
                record = {}

                record["pmid"] = art.findtext(".//PMID")
                if record["pmid"] not in pmid_set:
                    pmid_set.add(record["pmid"])
                    counter+=1
                else:
                    continue
                record["title"] = art.findtext(".//ArticleTitle")
                
                for aid in art.findall(".//ArticleIdList/ArticleId"):
                    id_type = aid.get("IdType", "").lower()
                    val = (aid.text or "").strip()
                    record["pmcid"] = None
                    if id_type == "pmc" and val:
                        # Normalize "PMC1234567" form
                        record["pmcid"] = val if val.startswith("PMC") else f"PMC{val}"
                        break
                        
                record["abstract"] = " ".join(
                    (a.text or "").strip()
                    for a in art.findall(".//AbstractText")
                    if a.text
                )

                authors = []
                for au in art.findall(".//Author"):
                    fore = au.findtext("ForeName") or ""
                    last = au.findtext("LastName") or ""
                    full = (fore + " " + last).strip()
                    affs = [
                        aff.text for aff in au.findall("AffiliationInfo/Affiliation")
                        if aff.text
                    ]
                    authors.append({"name": full, "affiliations": affs})
                record["authors"] = authors

                # Journal
                record["journal"] = art.findtext(".//Journal/Title")

                # DOI
                doi = None
                for node in art.findall(".//ArticleId"):
                    if node.get("IdType") == "doi":
                        doi = node.text
                        break
                record["doi"] = doi
                record["DOI_URL"] = f"https://doi.org/{doi}"
                # Keywords
                record["keywords"] = [kw.text for kw in art.findall(".//Keyword") if kw.text]

                # MeSH
                record["mesh_terms"] = [
                    mh.findtext("DescriptorName")
                    for mh in art.findall(".//MeshHeading")
                ]

                # Publication types
                record["article_types"] = [
                    t.text for t in art.findall(".//PublicationType") if t.text
                ]

                # Pub date
                year = art.findtext(".//PubDate/Year")
                fallback = art.findtext(".//DateCreated/Year")
                record["publication_date"] = year or fallback

                # Grants
                record["grants"] = [
                    {
                        "agency": g.findtext("Agency"),
                        "country": g.findtext("Country"),
                        "grant_id": g.findtext("GrantID")
                    }
                    for g in art.findall(".//Grant")
                ]
                pmcid = record["pmcid"]
                pmid = record["pmid"]
                record["url_pubmed"] = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None
                record["url_pmc_pdf"]  = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmcid}/pdf" if pmcid else None
                f.write(json.dumps(record) + "\n")
            
            time.sleep(delay)
            
    with open(pmid_file, "w") as f:
        for pmid in sorted(pmid_set):
            f.write(pmid + "\n")
    return counter

def collect_data(search_query: str, folder_ext: str, max_days: int):
    output_dir = Path(f"Output_{folder_ext}")
    output_dir.mkdir(exist_ok=True)
    output_file = f"Output_{folder_ext}/pubmed_time_trees_initial.jsonl"
    pmid_stream = stream_pubmed_pmids(search_query, max_days)
    new_find_count = fetch_pubmed_metadata_stream(pmid_stream, outfile=output_file)
    return new_find_count

