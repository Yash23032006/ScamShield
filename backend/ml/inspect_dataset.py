
from datasets import load_dataset
from collections import Counter

DATASET_ID = "rasheq/scam-shield-sms"

print(f"Loading dataset: {DATASET_ID}")

try:
    dataset = load_dataset(DATASET_ID)

    print("\nDATASET LOADED SUCCESSFULLY")

    for split_name, split_data in dataset.items():
        print(f"\n{'=' * 50}")
        print(f"SPLIT: {split_name.upper()}")
        print(f"Total records: {len(split_data)}")
        print(f"Columns: {split_data.column_names}")

        if "label" in split_data.column_names:
            labels = Counter(split_data["label"])
            print("Label distribution:")
            for label, count in labels.items():
                print(f"  {label}: {count}")

        print("\nFirst 5 records:")
        for row in split_data.select(range(min(5, len(split_data)))):
            print(row)

except Exception as error:
    print("\nDataset loading failed.")
    print("Error:", repr(error))
