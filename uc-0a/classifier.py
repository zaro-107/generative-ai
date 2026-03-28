"""
UC-0A — Complaint Classifier
Generated zero-shot classifier using HuggingFace Transformers (Option C).
"""
import argparse
import csv
import re
import warnings

# Suppress transformer warnings for clean output
warnings.filterwarnings("ignore")

import torch
from transformers import pipeline

VALID_CATEGORIES = [
    "Pothole", "Flooding", "Streetlight", "Waste", "Noise", 
    "Road Damage", "Heritage Damage", "Heat Hazard", "Drain Blockage"
]

SEVERITY_KEYWORDS = {
    "injury", "child", "school", "hospital", "ambulance", 
    "fire", "hazard", "fell", "collapse"
}


print("Initializing AI Transformer Model (this may take a moment to download)...")
# Using a distilled zero-shot classification model for high speed
try:
    classifier = pipeline(
        "zero-shot-classification", 
        model="typeform/distilbert-base-uncased-mnli",
        device=0 if torch.cuda.is_available() else -1
    )
    print("AI Model loaded successfully.")
except Exception as e:
    print(f"Error loading model: {e}")
    classifier = None

def classify_complaint(row: dict) -> dict:
    """
    Classify a single complaint row using an AI Transformer model
    and fallback keyword rules for specific rationale requirements.
    """
    desc = row.get("description", "").lower()
    
    # 1. Determine Priority based on severity keywords 
    priority = "Standard"
    matched_severity_word = None
    for word in SEVERITY_KEYWORDS:
        if re.search(r'\b' + word + r'\b', desc):
            priority = "Urgent"
            matched_severity_word = word
            break
            
    # 2. Determine Category strictly using AI zero-shot classification model
    category = "Other"
    flag = ""
    reason = ""
    ai_score = 0.0
    
    if classifier:
        result = classifier(desc, VALID_CATEGORIES)
        predicted_label = result['labels'][0]
        ai_score = result['scores'][0]
        
        # If AI is confident enough (score above 0.3 for MNLI is usually solid), use it
        if ai_score > 0.35:
            category = predicted_label
            if priority == "Urgent":
                reason = f"AI identified {category} with {ai_score:.2f} confidence and marked Urgent due to '{matched_severity_word}'."
            else:
                 reason = f"AI confidently identified category as {category} (score: {ai_score:.2f})."
        else:
            category = "Other"
            flag = "NEEDS_REVIEW"
            if priority == "Urgent":
                reason = f"Needs review as AI confidence was extremely low ({ai_score:.2f}), marked Urgent due to '{matched_severity_word}'."
            else:
                reason = f"Needs review because AI could not confidently identify a category (max score {ai_score:.2f})."
    else:
        reason = "AI model failed to load."
        flag = "NEEDS_REVIEW"
        
    output_row = row.copy()
    output_row["category"] = category
    output_row["priority"] = priority
    output_row["reason"] = reason
    output_row["flag"] = flag
    
    return output_row

def batch_classify(input_path: str, output_path: str):
    """
    Read input CSV, classify each row, write results CSV.
    Safely captures errors to allow the process to continue.
    """
    try:
        with open(input_path, mode='r', encoding='utf-8') as infile:
            reader = csv.DictReader(infile)
            fieldnames = reader.fieldnames
            
            # Ensure output headers include our new fields
            for new_field in ["category", "priority", "reason", "flag"]:
                if new_field not in fieldnames:
                    fieldnames.append(new_field)
                    
            rows_to_write = []
            
            # Read all rows into memory to count total
            all_rows = list(reader)
            total = len(all_rows)
            
            for i, row in enumerate(all_rows):
                print(f"Processing row {i+1}/{total} with AI Model...")
                try:
                    classified_row = classify_complaint(row)
                    rows_to_write.append(classified_row)
                except Exception as e:
                    failed_row = row.copy()
                    failed_row["category"] = "Other"
                    failed_row["priority"] = "Low"
                    failed_row["reason"] = f"Processing error: {str(e)}"
                    failed_row["flag"] = "NEEDS_REVIEW"
                    rows_to_write.append(failed_row)
                    print(f"Error processing row {row.get('complaint_id', 'UNKNOWN')}: {e}")
                    
        with open(output_path, mode='w', encoding='utf-8', newline='') as outfile:
            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows_to_write)
            
        print(f"Successfully processed {len(rows_to_write)} rows and saved to {output_path}")
        
    except FileNotFoundError:
        print(f"Error: Input file {input_path} not found.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="UC-0A Complaint Classifier")
    parser.add_argument("--input",  required=True, help="Path to test_[city].csv")
    parser.add_argument("--output", required=True, help="Path to write results CSV")
    args = parser.parse_args()
    batch_classify(args.input, args.output)
