import pandas as pd

def safe_eval(val):
    if isinstance(val, str):
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            try:
                return ast.literal_eval(val)
            except Exception:
                return None
    return val  # already a list or None



def keywords_to_list(keywords):
    if keywords is None:
        return ""
    output = ""
    for i in keywords:
        output = output+", "+i
    return output[2:]
    
def join_texts_for_input(row):
    title = f"Title: {row['title']}\n"
    #keywords = f"Keywords: {keywords_to_list(row['keywords'])}"
    mesh = f"MeSH terms: {keywords_to_list(row['mesh_terms'])}"
    abstract = f"Abstract: {row['abstract']}" 
    # Combine with priority order
    parts = [title, mesh, abstract]
    text = "".join(parts).strip()
    return text

def prepare_data(folder_ext: str):
    file_name = f'Output_{folder_ext}/pubmed_time_trees_initial.jsonl'
    df = pd.read_json(file_name, lines=True)
    df.drop(columns=["keywords","article_types","grants","authors", "doi"], inplace=True)
    df["mesh_terms"] = df["mesh_terms"].apply(safe_eval)
    df["input"] = df.apply(join_texts_for_input, axis=1)
    df.to_csv(f"Output_{folder_ext}/pubmed_new_papers_for_modeling.csv", index = False)
