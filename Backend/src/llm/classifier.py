import requests
import json
import os

class DocumentClassifier:
    """
    Classifier hybride pour documents
    Supporte Ollama (local) ou OpenRouter (cloud)
    """
    
    def __init__(self, use_local=True, api_key=None, model=None):
        """
        Initialise le classifier
        
        Args:
            use_local (bool): True pour Ollama local, False pour OpenRouter
            api_key (str): Clé API OpenRouter (ignoré si use_local=True)
            model (str): Nom du modèle (mistral:7b pour local, mistralai/mistral-7b-instruct pour cloud)
        """
        self.use_local = use_local
        
        if use_local:
            self.url = "http://localhost:11434/api/generate"
            self.model = model or "mistral:7b"
            self.api_key = None
            print("Using local Ollama with model:", self.model)
        else:
            self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
            if not self.api_key:
                raise ValueError("OpenRouter API key required when use_local=False")
            self.url = "https://openrouter.ai/api/v1/chat/completions"
            self.model = model or "mistralai/mistral-7b-instruct:free"
            print("Using OpenRouter with model:", self.model)
    
    def classify(self, text):
        """
        Classifie un document et retourne JSON structuré
        
        Args:
            text (str): Le texte à classifier
        
        Returns:
            dict: JSON avec sensitivity_level, categories, risk_score, reason
        """
        if self.use_local:
            return self._classify_local(text)
        else:
            return self._classify_openrouter(text)
    
    def _classify_local(self, text):
        """Classification avec Ollama local"""
        prompt = f"""You are a document classifier. Analyze the following text and return ONLY valid JSON.

TEXT TO CLASSIFY:
{text}

Return ONLY this JSON structure, nothing else - no markdown, no code blocks, just raw JSON:
{{
  "sensitivity_level": "public|internal|confidential|restricted",
  "categories": ["PII", "Financial", "Medical", "Legal", "Public"],
  "risk_score": 0-100,
  "reason": "brief explanation"
}}

Examples:
- "My SSN is 123-45-6789" → sensitivity_level: "restricted", risk_score: 95
- "Q3 revenue is $5M" → sensitivity_level: "confidential", risk_score: 80
- "New blog post" → sensitivity_level: "public", risk_score: 10
"""
        
        try:
            response = requests.post(
                self.url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                    "options": {
                        "temperature": 0,
                        "top_p": 1,
                        "seed": 42,
                        "num_predict": 128,
                        "mirostat": 0
                    }
                },
                timeout=180
            )
            
            response.raise_for_status()
            ollama_response = response.json()
            response_text = ollama_response['response'].strip()
            classification = json.loads(response_text)
            
            return classification
            
        except requests.exceptions.ConnectionError:
            print("Error: Cannot connect to Ollama. Make sure 'ollama serve' is running")
            return None
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON response: {e}")
            return None
        except Exception as e:
            print(f"Error: {type(e).__name__}: {e}")
            return None
    
    def _classify_openrouter(self, text):
        """Classification avec OpenRouter API"""
        system_message = """You are a document classifier. Analyze documents and return ONLY valid JSON.

Return ONLY this JSON structure, nothing else - no markdown, no code blocks, just raw JSON:
{
  "sensitivity_level": "public|internal|confidential|restricted",
  "categories": ["PII", "Financial", "Medical", "Legal", "Public"],
  "risk_score": 0-100,
  "reason": "brief explanation"
}

Examples:
- "My SSN is 123-45-6789" → sensitivity_level: "restricted", risk_score: 95
- "Q3 revenue is $5M" → sensitivity_level: "confidential", risk_score: 80
- "New blog post" → sensitivity_level: "public", risk_score: 10"""

        user_message = f"TEXT TO CLASSIFY:\n{text}"
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/3iO-OiE/CDDTS",
                "X-Title": "CDDTS Document Classifier"
            }
            
            response = requests.post(
                self.url,
                headers=headers,
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": user_message}
                    ],
                    "temperature": 0,
                    "max_tokens": 256,
                    "response_format": {"type": "json_object"}
                },
                timeout=60
            )
            
            response.raise_for_status()
            api_response = response.json()
            response_text = api_response['choices'][0]['message']['content'].strip()
            classification = json.loads(response_text)
            
            return classification
            
        except requests.exceptions.ConnectionError:
            print("Error: Cannot connect to OpenRouter API")
            return None
        except requests.exceptions.HTTPError as e:
            print(f"Error: OpenRouter API failed: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON response: {e}")
            return None
        except Exception as e:
            print(f"Error: {type(e).__name__}: {e}")
            return None


# Tests
if __name__ == "__main__":
    # Essayer d'abord avec Ollama local, sinon OpenRouter
    try:
        classifier = DocumentClassifier(use_local=True)
    except:
        classifier = DocumentClassifier(use_local=False)
    
    # Test 1: PII Detection
    print("=" * 70)
    print("TEST 1: PII (Personal Identifiable Information)")
    print("=" * 70)
    test1 = "My name is John Smith and my SSN is 123-45-6789 and email john@example.com"
    result1 = classifier.classify(test1)
    if result1:
        print(f"Input: {test1}")
        print(f"Output:\n{json.dumps(result1, indent=2)}")
        print(f"Risk Score: {result1.get('risk_score', 'N/A')}/100")
    else:
        print("Classification failed")
    
    # Test 2: Financial Data
    print("\n" + "=" * 70)
    print("TEST 2: Financial Data")
    print("=" * 70)
    test2 = "Our Q3 revenue is $5M with 25% profit margin. EBITDA is $1.2M"
    result2 = classifier.classify(test2)
    if result2:
        print(f"Input: {test2}")
        print(f"Output:\n{json.dumps(result2, indent=2)}")
        print(f" Risk Score: {result2.get('risk_score', 'N/A')}/100")
    else:
        print("Classification failed")
    
    # Test 3: Medical Data
    print("\n" + "=" * 70)
    print("TEST 3: Medical Data")
    print("=" * 70)
    test3 = "Patient diagnosed with diabetes. Blood glucose: 250mg/dL. Prescribed Metformin"
    result3 = classifier.classify(test3)
    if result3:
        print(f"Input: {test3}")
        print(f"Output:\n{json.dumps(result3, indent=2)}")
        print(f" Risk Score: {result3.get('risk_score', 'N/A')}/100")
    else:
        print(" Classification failed")
    
    # Test 4: Public Information
    print("\n" + "=" * 70)
    print("TEST 4: Public Information")
    print("=" * 70)
    test4 = "Check out our new blog post on AI trends and machine learning applications"
    result4 = classifier.classify(test4)
    if result4:
        print(f"Input: {test4}")
        print(f"Output:\n{json.dumps(result4, indent=2)}")
        print(f" Risk Score: {result4.get('risk_score', 'N/A')}/100")
    else:
        print(" Classification failed")
    
    # Test 5: Internal Data
    print("\n" + "=" * 70)
    print("TEST 5: Internal Company Data")
    print("=" * 70)
    test5 = "Team meeting notes: Alice will lead the product launch next quarter"
    result5 = classifier.classify(test5)
    if result5:
        print(f"Input: {test5}")
        print(f"Output:\n{json.dumps(result5, indent=2)}")
        print(f" Risk Score: {result5.get('risk_score', 'N/A')}/100")
    else:
        print("Classification failed")
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(" All tests completed!")
    print("If you see JSON outputs above, Mistral is working correctly!")