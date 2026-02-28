import os
import json
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure the Gemini API client
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# We use the recommended gemini-1.5-pro model (which replaces the older gemini-pro)
MODEL_NAME = "gemini-2.5-flash"

def interpret_query(user_query: str) -> dict:
    """
    Uses the Gemini API to interpret a natural language query and extract structured parameters.
    Returns a strict JSON dictionary. If the query is unclear, returns {"clarification_needed": True}.
    """
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in environment variables.")

    try:
        model = genai.GenerativeModel(MODEL_NAME)
        
        prompt = f"""
You are an expert natural language processing agent for a Business Intelligence platform.
Your task is to extract structured parameters from the user's query and return ONLY a valid JSON object. 

Extract the following:
1. "intents": A list of requested summaries. Must be one or more of: "pipeline", "revenue" (use this also for collections/outstanding/billing), or "sector_performance". Return an array of strings.
2. "sector": The name of the industry or sector mentioned (e.g., "Technology", "Healthcare"). If not mentioned, set to null.
3. "time_period": The quarter or year mentioned (e.g., "Q1 2024", "2023"). If not mentioned, set to null.

If you cannot determine the intent or the query is completely unclear, return this exact JSON:
{{"clarification_needed": true}}

Do NOT include any markdown formatting like ```json or ```. Return the raw JSON string ONLY.

User Query: "{user_query}"
        """
        
        # Adding some generation config to enforce deterministic behavior
        generation_config = genai.types.GenerationConfig(
            temperature=0.0,
        )
        
        response = model.generate_content(prompt, generation_config=generation_config)
        raw_text = response.text.strip()
        
        # Cleanup potential markdown if the model hallucinates it despite instructions
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
            
        raw_text = raw_text.strip()
        
        # Parse and return JSON
        return json.loads(raw_text)
        
    except json.JSONDecodeError as e:
        # Fallback if the model fails to return valid JSON
        return {"error": f"Failed to parse JSON from AI response: {str(e)}", "raw_response": response.text}
    except Exception as e:
        return {"error": f"An error occurred during API call: {str(e)}"}

if __name__ == "__main__":
    # Test queries
    test_queries = [
        "What is our pipeline summary for Q1?",
        "Show me sector performance in Healthcare.",
        "Give me the revenue summary for 2024.",
        "What's the weather like today?", # Should trigger clarification_needed
    ]
    
    # Uncomment to test
    # for q in test_queries:
    #     print(f"Query: {q}")
    #     print(f"Result: {json.dumps(interpret_query(q), indent=2)}\n")
    pass
