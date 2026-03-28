skills:
  - name: classify_complaint
    description: Processes a single citizen complaint description string to determine its category, priority, reason, and whether it needs review.
    input: A single string representing the citizen complaint description.
    output: A structured record containing category (string, strictly from allowed list), priority (string: Urgent, Standard, or Low), reason (string, one sentence citing specific words), and flag (string, 'NEEDS_REVIEW' or blank).
    error_handling: If the complaint description is completely unreadable or severely ambiguous, fallback to category 'Other', set flag to 'NEEDS_REVIEW', and explain the ambiguity in the reason field.

  - name: batch_classify
    description: Reads a batch of complaints from an input CSV file, applies the classify_complaint skill to each row, and writes the classified records to an output CSV file.
    input: File path to the input CSV containing citizen complaint rows.
    output: File path to the output CSV containing the original data populated with category, priority, reason, and flag columns.
    error_handling: If a row fails to process during batch execution, skip to the next row, and log the error. Ensure the output file retains the failed row with a 'NEEDS_REVIEW' flag and processing error in the reason field.
