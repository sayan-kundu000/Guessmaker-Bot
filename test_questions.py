import json
import os

# Path to the JSON file containing the test data
JSON_PATH = os.path.join(os.path.dirname(__file__), "test_targets.json")

def load_targets():
    """Loads TEST_TARGETS from the JSON file."""
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading {JSON_PATH}: {e}")
            return {}
    return {}

# Load the targets once when the module is imported
TEST_TARGETS = load_targets()

if __name__ == "__main__":
    total_targets = len(TEST_TARGETS)
    males = sum(1 for t in TEST_TARGETS.values() if t.get("gender") == "Male")
    females = sum(1 for t in TEST_TARGETS.values() if t.get("gender") == "Female")
    total_questions = sum(len(t.get("questions", [])) for t in TEST_TARGETS.values())
    
    print("=" * 52)
    print("       GUESSMAKER TEST DATASET SUMMARY")
    print("=" * 52)
    print(f"Total Targets: {total_targets}")
    print(f"Total Males:   {males}")
    print(f"Total Females: {females}")
    print(f"Total Questions: {total_questions}")
    if total_targets > 0:
        print(f"Average Questions per Target: {total_questions / total_targets:.2f}")
    print("=" * 52)
    print("Targets List:")
    for i, name in enumerate(sorted(TEST_TARGETS.keys()), 1):
        print(f"  {i:3}. {name}")
    print("=" * 52)