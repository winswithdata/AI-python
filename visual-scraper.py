# # Runtime Environment
# Python Version: 3.12.3
# google-generativeai==0.8.6
# pandas==2.2.3
# pillow==11.0.0
# openpyxl==3.1.5
# python-dotenv==1.0.1

# %%
# 1. Setup
import os
import time
import pandas as pd
import PIL.Image
# pip install google-genai
from google import genai
from dotenv import load_dotenv
import json
import glob

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


# %%
# 2. Define the Vision Extractor Function
def extract_data_from_image(image_path):
    img = PIL.Image.open(image_path)

    prompt = """
    Analyze this image. It is a receipt or invoice.
    Extract the following fields:
    - date: (The date found, or null)
    - store_name: (The name of the store or vendor)
    - total_amount: (The final total, numeric only)
    - category: (Infer the category: Groceries, Tech, Restaurant, Other)
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=[prompt, img],
            config={
                "response_mime_type": "application/json"
            }
        )

        return response.text

    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return None


# %%
# Micro-Demo: Test it on one file to prove it works before looping
test_file = "images/receipt_grocery.jpg"
print(extract_data_from_image(test_file))


# %%
# 3. Batch Process the Folder
image_files = glob.glob("images/*.jpg") + glob.glob("images/*.png")

all_data = []

print(f"Found {len(image_files)} images to process...")

for file_path in image_files:
    # Get the JSON string from Gemini
    json_result = extract_data_from_image(file_path)
    
    if json_result:
        try:
            # Convert string to Python Dictionary
            data_dict = json.loads(json_result)
            
            all_data.append(data_dict)
            print(f"Found Total: {data_dict.get('total_amount')}")
            
        except json.JSONDecodeError:
            print(f"Failed to parse JSON for {file_path}")
            
    # pause to respect API Rate Limits
    time.sleep(2)

# %%
# optional
def extract_data_from_all_images(image_paths):
    images = [PIL.Image.open(p) for p in image_paths]

    prompt = """
    You will be given multiple receipt images.

    For EACH image, extract:
    - date
    - store_name
    - total_amount
    - category

    Return a JSON array.
    Order must match the input image order.
    Use null if a field is missing.
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=[prompt, *images],
            config={"response_mime_type": "application/json"}
        )

        return json.loads(response.text)

    except Exception as e:
        print(f"Batch error: {e}")
        return None

# results = extract_data_from_images(image_files)
# print(results)

# %%
# 4. Save to Excel
if all_data:
    df = pd.DataFrame(all_data)
    
    # Reorder columns for better readability
    desired_order = ['date', 'store_name', 'category', 'total_amount', 'source_file']
    
    # Ensure all columns exist (in case AI missed one)
    for col in desired_order:
        if col not in df.columns:
            df[col] = None
            
    # Select and Save
    df = df[desired_order]
    df.to_excel("scraped_expenses.xlsx", index=False)
    
    print(df.head())
else:
    print("No data found.")
# %%

