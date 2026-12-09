import argparse
from analytics import (
    sales_summary,
    sales_trend,
    product_performance,
    store_performance,
    inventory_levels,
    days_of_cover,
    stockout_risks,
    replenishment_needs,
    slow_moving_products
)
from data_loader import load_data
from dataclasses import asdict, is_dataclass
import json
import sys 

def build_response(operation, result):
    return {
        "status": "success",
        "operation": operation,
        "count": len(result) if isinstance(result, list) else 1,
        "data": result
    }
    
def main():
    # Set up argument parser
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "operation",
        help="Analytics operation to execute"
    )

    args = parser.parse_args()

    print("Selected operation:", args.operation, file=sys.stderr)
    
    # Mapping of operation names to functions
    operations = {
    "sales_summary": sales_summary,
    "sales_trend": sales_trend,
    "product_performance": product_performance,
    "store_performance": store_performance,
    "inventory_levels": inventory_levels,
    "days_of_cover": days_of_cover,
    "stockout_risks": stockout_risks,
    "replenishment_needs": replenishment_needs,
    "slow_moving_products": slow_moving_products
}

    if args.operation in operations:
        selected_function = operations[args.operation]

    else:
        parser.error(f"Unknown operation: {args.operation}")


    # Load data and execute the selected function
    data = load_data()
    result = selected_function(data)

    if is_dataclass(result): #check whether the result is a dataclass instance
        func_dict = asdict(result)
    elif isinstance(result, list) and all(is_dataclass(item) for item in result): #check whether the result is a list of dataclass instances
        func_dict = [asdict(item) for item in result]
    else:
        func_dict = result

    response = build_response(args.operation, func_dict) 

    json_result = json.dumps(response, indent=2)

    print("Selected function:", selected_function.__name__, file=sys.stderr)
    print(json_result)

    

if __name__ == "__main__":
    main()