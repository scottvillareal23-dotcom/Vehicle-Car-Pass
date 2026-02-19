import pandas as pd
from pymongo import MongoClient
import os
import glob

# --- CONFIGURATION ---
directory = r"C:\Users\scott\.gemini\antigravity\scratch\Vehicle Car Pass"

# 1. AUTO-DETECT FILE
search_path = os.path.join(directory, "*.csv")
files_found = glob.glob(search_path)

if not files_found:
    print(f"❌ ERROR: No CSV file found in {directory}")
    exit()

file_path = files_found[0]
print(f"📂 Processing: {os.path.basename(file_path)}")

# 2. CONNECT TO MONGO
client = MongoClient("mongodb://localhost:27017/")
db = client["vehicle_pass_system"]
collection = db["vehicles"]

try:
    # 3. LOAD DATA (Latin1 for special characters like 'ñ')
    df = pd.read_csv(file_path, encoding='latin1')
    df = df.fillna("")
    print(f"📊 Raw rows loaded: {len(df)}")

    # --- DEDUPLICATION LOGIC ---
    # Create a temporary clean plate column
    df['clean_plate'] = df['Plate Number'].astype(str).str.strip().str.upper().str.replace(" ", "")

    # Filter out empty plates
    df = df[df['clean_plate'] != ""]

    # Sort by Timestamp descending (Latest date first)
    if 'Timestamp' in df.columns:
        df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
        df = df.sort_values(by='Timestamp', ascending=False)
    
    # Drop Duplicates (Keep first/newest)
    initial_count = len(df)
    df = df.drop_duplicates(subset=['clean_plate'], keep='first')
    dropped_count = initial_count - len(df)
    
    if dropped_count > 0:
        print(f"✂️  Removed {dropped_count} duplicate entries.")

    # 4. PREPARE FOR INSERT
    documents_to_insert = []

    for index, row in df.iterrows():
        def get_val(col_name):
            return str(row.get(col_name, "")).strip()

        doc = {
            "status": "Active",
            "role": get_val("Classification"),
            "timestamp_registered": str(row.get("Timestamp", "")),
            
            "owner": {
                "full_name": f"{get_val('First Name')} {get_val('Family Name')}",
                "email": get_val("Email Address"),
                "mobile": get_val("Mobile Number"),
                "address": get_val("Address"),
            },
            
            "vehicle": {
                "plate_number": row['clean_plate'], 
                "type": get_val("Vehicle Type (Motorcycle, Tricycle, Car, etc)"),
                "brand": get_val("Brand"),
                "color": get_val("Color"),
                "or_number": get_val("OR Number"),
                "cr_number": get_val("CR No")
            },
            
            "documents": {
                "or_url": get_val("Copy of OR"),
                "cr_url": get_val("Copy of CR")
            },
            
            "logs": []
        }
        documents_to_insert.append(doc)

    # 5. INSERT
    if documents_to_insert:
        # --- FIX IS HERE: Code MUST follow the indentation ---
        collection.delete_many({}) 
        collection.insert_many(documents_to_insert)
        
        # Create Index
        collection.create_index([("vehicle.plate_number", 1)], unique=True)
        
        print(f"🚀 Success! Imported {len(documents_to_insert)} unique vehicles.")
        print("⚡ Unique Index created on 'vehicle.plate_number'.")
    else:
        print("⚠️ No valid data to import.")

except Exception as e:
    print(f"❌ Error: {e}")
    