from dataclasses import asdict
from data_loader import load_data
from analytics import sales_summary, stockout_risks
import json
# Load the retail data
data = load_data()

# Calculate the sales summary
result = sales_summary(data)

# Convert the dataclass object into a dictionary
summary_dict = asdict(result)

print(summary_dict)

import json

json_result = json.dumps(summary_dict, indent=2)

print(json_result)

# Calculate stockout risks
risks = stockout_risks(data)

# Convert dataclass results into dictionaries
risks_dict = [asdict(item) for item in risks]

# Convert dictionaries into JSON
risks_json = json.dumps(risks_dict, indent=2)

print(risks_json)