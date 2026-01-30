import numpy as np
import pandas as pd
from datasets import DatasetDict, Dataset
from transformers import BitsAndBytesConfig, AutoModelForSequenceClassification
from peft import LoraConfig, prepare_model_for_kbit_training, get_peft_model
from transformers import AutoTokenizer
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.metrics import balanced_accuracy_score, classification_report
from transformers import DataCollatorWithPadding
from transformers import Trainer, TrainingArguments
import torch.nn.functional as F
from tqdm import tqdm
from peft import PeftModel
import os
import torch
import torch.nn.functional as F  # For softmax

os.environ["WANDB_DISABLED"] = "true"
torch._dynamo.config.suppress_errors = True

def run_llama(folder_ext: str):
  try:
    test_df = pd.read_csv(f"Output_{folder_ext}/pubmed_new_papers_for_modeling.csv")
  except:
    return "Error reading pubmed_new_papers_for_modeling.csv file."

  try:
    # load LLaMA model
    quantization_config = BitsAndBytesConfig(
      load_in_4bit = True,
      bnb_4bit_quant_type = 'nf4',
      bnb_4bit_use_double_quant = True,
      bnb_4bit_compute_dtype = torch.bfloat16
      )
    # Path to the directory where the model and tokenizer were saved
    model_path = "llama3_1_8b_lora_finetuned_GPU"

    # Load the tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_path)

    # Load the base LLaMA model (assuming you're using a LLaMA checkpoint for the base model)
    base_model_name = "./llama-3.1-8b"  
    base_model = AutoModelForSequenceClassification.from_pretrained(
      base_model_name,
      quantization_config=quantization_config,
      num_labels=2,
      device_map='auto'
      )
    # Load the PEFT-wrapped model (this is important for LoRA fine-tuning)
    model = PeftModel.from_pretrained(base_model, model_path) 
    tokenizer = AutoTokenizer.from_pretrained(model_path, add_prefix_space=True)

    tokenizer.pad_token_id = tokenizer.eos_token_id
    tokenizer.pad_token = tokenizer.eos_token
    model.config.pad_token_id = tokenizer.pad_token_id
    model.config.use_cache = False
    model.config.pretraining_tp = 1
    print("[INFO] Model loaded. Generating predictions now...")
  except:
    return "Error during loading the model."

  def generate_predictions(model, df_test):
    sentences = df_test.input.tolist()
    #print(len(sentences))
    batch_size = 8  # Process one example at a time
    all_outputs = []
    all_class_1_probs = []  # List to store probability for class 1

    for i in range(0, len(sentences), batch_size):
      if i+1%100 == 0:
        print(f"\t\tFirst {i} papers checked.")
      batch_sentences = sentences[i:i + batch_size]
      inputs = tokenizer(batch_sentences, return_tensors="pt",
      padding=True, truncation=True, max_length=1024)
      inputs = {k: v.to('cuda' if torch.cuda.is_available() else 'cpu') for k, v in inputs.items()}

      with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs['logits']
        all_outputs.append(logits)
        # Apply softmax to get probabilities for both classes
        probabilities = F.softmax(logits, dim=-1)  # Softmax over the class dimension
        # Probability of class 1 is the second element in the probability vector
        prob_class_1 = probabilities[:, 1]  # Keep it as a tensor
        # Store the probability of class 1 as a tensor
        all_class_1_probs.append(prob_class_1)

    # Concatenate all the outputs and class 1 probabilities (now they're tensors)
    final_outputs = torch.cat(all_outputs, dim=0)
    df_test['predictions'] = final_outputs.argmax(axis=1).cpu().numpy()  # Predicted class (0 or 1)
    # Concatenate all class 1 probabilities (this is a tensor now)
    all_probs_tensor = torch.cat(all_class_1_probs, dim=0).cpu()
    df_test['class_1_probability'] = all_probs_tensor.tolist()


  try:
    generate_predictions(model, test_df)
  except:
    return "Error during generating predictions."

  test_df.drop(columns=["input"], inplace=True)
  test_df.to_csv(f"Output_{folder_ext}/new_papers_labeled.csv", index = False)
  return "Labeled data saved."

