"""
Chat Agent
Interactive CLI chat interface using Gemini API
"""
import json
import logging
import os
import sys
from typing import Dict, Any, List
from pathlib import Path
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Setup logging
Path("logs").mkdir(exist_ok=True)
logger = logging.getLogger("chat_agent")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler("logs/chat_agent.log")
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    logger.addHandler(fh)

load_dotenv()

class ChatAgent:
    def __init__(self):
        self.data_dir = Path("data")
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not set. Chat will not work.")
            self.client = None
        else:
            self.client = genai.Client(api_key=self.api_key)
            
        self.model = "gemini-2.5-flash"
        self.history = []

    def load_data(self) -> Dict[str, Any]:
        """Load all data files to build context"""
        context_data = {}
        files_to_load = [
            "polymarket_wallets.json",
            "kalshi_markets.json",
            "categorized_wallets.json",
            "enriched_wallets.json"
        ]
        
        for file in files_to_load:
            path = self.data_dir / file
            if path.exists():
                try:
                    with open(path, "r") as f:
                        data = json.load(f)
                        # We limit what gets sent to not blow up context window
                        if file == "polymarket_wallets.json":
                            context_data["total_polymarket_wallets"] = len(data)
                        elif file == "kalshi_markets.json":
                            context_data["top_kalshi_markets"] = list(data.keys())
                        elif file == "categorized_wallets.json":
                            summary = {}
                            for cat, wallets in data.items():
                                summary[cat] = len(wallets)
                            context_data["categories_summary"] = summary
                        elif file == "enriched_wallets.json":
                            # Only include top 5 per category which this file inherently has
                            context_data["top_wallets_enriched"] = data
                except Exception as e:
                    logger.error(f"Error loading {file}: {e}")
                    
        return context_data

    def _build_system_prompt(self, context_data: Dict) -> str:
        prompt = (
            "You are a prediction market research assistant. You have access to data about consistent traders "
            "on Polymarket and Kalshi prediction markets. Help the user decide which traders to copy-trade "
            "based on their niche expertise and consistency scores. Always cite specific wallet addresses and "
            "scores when making recommendations.\n\n"
            "Here is the collected data context:\n"
            f"{json.dumps(context_data, indent=2)}\n"
        )
        return prompt

    def chat(self):
        if not self.client:
            print("\nError: Set GEMINI_API_KEY in .env to use chat interface.")
            return

        print("Loading data context for chat...")
        context_data = self.load_data()
        
        system_prompt = self._build_system_prompt(context_data)
        
        print("\n" + "="*50)
        print("Chat Agent Initialized (Type 'quit' or 'exit' to stop)")
        print(f"Model: {self.model}")
        print("="*50 + "\n")
        
        # Store context in history as normal user message since its simpler or we could pass systemInstruction
        try:
            chat = self.client.chats.create(
                model=self.model,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.7,
                )
            )
        except Exception as e:
            logger.error(f"Error initializing chat: {e}")
            print(f"Failed to initialize chat model: {e}")
            return
            
        while True:
            try:
                user_msg = input("You: ")
                if user_msg.strip().lower() in ['quit', 'exit']:
                    print("Goodbye!")
                    break
                    
                if not user_msg.strip():
                    continue

                response = chat.send_message(user_msg)
                
                print(f"\nAssistant: {response.text}\n")
                
            except Exception as e:
                logger.error(f"Chat error: {e}")
                print(f"\nAPI Error: {e}\n")

if __name__ == "__main__":
    agent = ChatAgent()
    agent.chat()