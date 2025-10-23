import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    print("❌ No API key found in .env file")
    exit()

genai.configure(api_key=api_key)

print("🔍 Checking available models...")
print("=" * 50)

try:
    models = list(genai.list_models())
    if models:
        print("✅ Available models:")
        for model in models:
            print(f"📝 Name: {model.name}")
            print(f"   Description: {model.description}")
            print(f"   Supported methods: {model.supported_generation_methods}")
            print("-" * 30)
    else:
        print("❌ No models found")
except Exception as e:
    print(f"❌ Error listing models: {e}")