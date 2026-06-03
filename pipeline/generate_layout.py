"""
Generates store_layout.json for Brigade Bangalore based on real POS data.
Zones derived from dep_name categories in actual transaction data.
Camera polygons are placeholder — tune after inspecting actual footage.

Run this first before the detection pipeline if store_layout.json is absent:
    python pipeline/generate_layout.py
"""
import json
import os

layout = {
    "stores": [{
        "store_id": "STORE_BLR_002",
        "name": "Brigade Bangalore",
        "city": "Bangalore",
        "address": "Brigade Road, Bengaluru, Karnataka 560001",
        "open_time": "2026-04-10T06:30:00Z",   # 12:00 IST
        "close_time": "2026-04-10T16:09:00Z",  # 21:39 IST (last transaction)
        "cameras": [
            {
                "camera_id": "CAM_ENTRY_01",
                "type": "entry_exit",
                "description": "Main entrance/exit threshold — primary for direction detection"
            },
            {
                "camera_id": "CAM_FLOOR_01",
                "type": "floor",
                "description": "Main floor coverage — overlaps with entry camera at Brigade Rd"
            },
            {
                "camera_id": "CAM_BILLING_01",
                "type": "billing",
                "description": "Billing counter and queue area"
            }
        ],
        "zones": [
            # Polygons normalised (0.0-1.0) to frame dimensions
            # TUNE THESE after visually inspecting the actual Brigade Bangalore footage
            # Layout based on dep_name mapping from POS data:
            # makeup -> MAKEUP | skin -> SKINCARE | bath-and-body -> BATH_BODY
            # hair -> HAIR | fragrance -> FRAGRANCE | personal-care -> PERSONAL_CARE
            {
                "zone_id": "MAKEUP",
                "name": "Makeup & Colour",
                "dep_name": "makeup",
                "polygon": [[0.0, 0.0], [0.4, 0.0], [0.4, 0.5], [0.0, 0.5]]
            },
            {
                "zone_id": "SKINCARE",
                "name": "Skincare & Treatments",
                "dep_name": "skin",
                "polygon": [[0.4, 0.0], [0.8, 0.0], [0.8, 0.5], [0.4, 0.5]]
            },
            {
                "zone_id": "BATH_BODY",
                "name": "Bath & Body",
                "dep_name": "bath-and-body",
                "polygon": [[0.0, 0.5], [0.3, 0.5], [0.3, 0.85], [0.0, 0.85]]
            },
            {
                "zone_id": "HAIR",
                "name": "Hair Care",
                "dep_name": "hair",
                "polygon": [[0.3, 0.5], [0.6, 0.5], [0.6, 0.85], [0.3, 0.85]]
            },
            {
                "zone_id": "FRAGRANCE",
                "name": "Fragrance",
                "dep_name": "fragrance",
                "polygon": [[0.6, 0.5], [0.8, 0.5], [0.8, 0.85], [0.6, 0.85]]
            },
            {
                "zone_id": "PERSONAL_CARE",
                "name": "Personal Care",
                "dep_name": "personal-care",
                "polygon": [[0.8, 0.0], [1.0, 0.0], [1.0, 0.85], [0.8, 0.85]]
            },
            {
                "zone_id": "BILLING",
                "name": "Billing Counter",
                "dep_name": None,
                "polygon": [[0.0, 0.85], [1.0, 0.85], [1.0, 1.0], [0.0, 1.0]]
            }
        ],
        "store_facts": {
            "pos_store_id": "ST1008",
            "operating_date": "2026-04-10",
            "first_transaction_ist": "12:15",
            "last_transaction_ist": "21:39",
            "total_orders": 24,
            "total_gmv_inr": 44920,
            "staff": [
                {"name": "kasthuri v", "employee_code": "CL2063", "salesperson_id": 1178},
                {"name": "Zufishan Khazra", "employee_code": "CL2727", "salesperson_id": 971},
                {"name": "Shashikala .", "employee_code": "CL1997", "salesperson_id": 523},
                {"name": "Naziya Begum", "employee_code": "CL2541", "salesperson_id": 737},
                {"name": "Priya v", "employee_code": "CL2680", "salesperson_id": 1190}
            ],
            "active_promotions": [
                "Buy 2 Get 1 on PB",
                "Buy 2 Get 2 on Sheet Mask",
                "Buy 2 Get 1 Faces and Ny bae",
                "FLAT 40% OFF ON NON USM-1",
                "Buy 1 @ 10% Foxtale Event",
                "B2@15% off Maybelline-BAU"
            ]
        }
    }]
}

os.makedirs("resources", exist_ok=True)
output_path = "resources/store_layout.json"
with open(output_path, "w") as f:
    json.dump(layout, f, indent=2)

print(f"Generated {output_path}")
print(f"  Store: {layout['stores'][0]['name']} ({layout['stores'][0]['store_id']})")
print(f"  Cameras: {[c['camera_id'] for c in layout['stores'][0]['cameras']]}")
print(f"  Zones: {[z['zone_id'] for z in layout['stores'][0]['zones']]}")
print()
print("NOTE: Zone polygons are approximate. Tune after inspecting actual footage.")
