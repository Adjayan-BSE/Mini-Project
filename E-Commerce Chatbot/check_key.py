# Create a file named check.py and paste this
import google.generativeai as genai
import os

# Replace with your ACTUAL key for this test only
os.environ["GOOGLE_API_KEY"] = "AIzaSyDUlCzQkSTFUdSwph31M7DUqCWI-duh2u" 
genai.configure(api_key=os.environ["GOOGLE_API_KEY"])

print("Listing available models...")
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(m.name)
except Exception as e:
    print(f"Error: {e}")