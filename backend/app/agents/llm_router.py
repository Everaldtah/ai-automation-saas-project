import httpx
from typing import Optional, Dict, Any, List
from openai import OpenAI
from anthropic import Anthropic
from app.core.config import settings


class LLMRouter:
    """Routes requests to appropriate LLM provider with fallback support"""
    
    def __init__(self, provider: Optional[str] = None):
        self.provider = provider or settings.default_llm_provider
        self.clients = {}
        self._init_clients()
    
    def _init_clients(self):
        """Initialize LLM clients based on available API keys"""
        if settings.openai_api_key:
            self.clients['openai'] = OpenAI(api_key=settings.openai_api_key)
        
        if settings.anthropic_api_key:
            self.clients['anthropic'] = Anthropic(api_key=settings.anthropic_api_key)
        
        # Local LLM doesn't need initialization, uses HTTP requests
        if settings.local_llm_url:
            self.clients['local'] = None  # Will use httpx
    
    def _get_fallback_provider(self) -> Optional[str]:
        """Get fallback provider if primary is unavailable"""
        available = list(self.clients.keys())
        if self.provider in available:
            return self.provider
        # Priority: openai > anthropic > local
        for p in ['openai', 'anthropic', 'local']:
            if p in available:
                return p
        return None
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[Dict]] = None
    ) -> Dict[str, Any]:
        """Send chat completion request to appropriate provider"""
        provider = self._get_fallback_provider()
        
        if not provider:
            raise ValueError("No LLM provider available. Please configure API keys.")
        
        if provider == 'openai':
            return await self._openai_completion(messages, model, temperature, max_tokens, tools)
        elif provider == 'anthropic':
            return await self._anthropic_completion(messages, model, temperature, max_tokens, tools)
        elif provider == 'local':
            return await self._local_completion(messages, model, temperature, max_tokens, tools)
        
        raise ValueError(f"Unknown provider: {provider}")
    
    async def _openai_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str],
        temperature: float,
        max_tokens: Optional[int],
        tools: Optional[List[Dict]]
    ) -> Dict[str, Any]:
        """OpenAI chat completion"""
        client = self.clients['openai']
        model = model or "gpt-4o-mini"
        
        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        
        response = client.chat.completions.create(**kwargs)
        
        return {
            "content": response.choices[0].message.content,
            "tool_calls": response.choices[0].message.tool_calls if hasattr(response.choices[0].message, 'tool_calls') else None,
            "model": model,
            "provider": "openai",
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
        }
    
    async def _anthropic_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str],
        temperature: float,
        max_tokens: Optional[int],
        tools: Optional[List[Dict]]
    ) -> Dict[str, Any]:
        """Anthropic Claude completion"""
        client = self.clients['anthropic']
        model = model or "claude-3-5-sonnet-20241022"
        
        # Convert OpenAI format to Anthropic format
        system_msg = ""
        anthropic_messages = []
        for msg in messages:
            if msg.get("role") == "system":
                system_msg = msg.get("content", "")
            else:
                anthropic_messages.append(msg)
        
        kwargs = {
            "model": model,
            "messages": anthropic_messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 4096,
        }
        if system_msg:
            kwargs["system"] = system_msg
        if tools:
            kwargs["tools"] = tools
        
        response = client.messages.create(**kwargs)
        
        content = ""
        tool_calls = None
        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                if not tool_calls:
                    tool_calls = []
                tool_calls.append({
                    "id": block.id,
                    "function": {
                        "name": block.name,
                        "arguments": block.input
                    }
                })
        
        return {
            "content": content,
            "tool_calls": tool_calls,
            "model": model,
            "provider": "anthropic",
            "usage": {
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens + response.usage.output_tokens
            }
        }
    
    async def _local_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str],
        temperature: float,
        max_tokens: Optional[int],
        tools: Optional[List[Dict]]
    ) -> Dict[str, Any]:
        """Local LLM completion (LM Studio, Ollama, etc.)"""
        url = f"{settings.local_llm_url}/chat/completions"
        model = model or settings.local_llm_model or "local-model"
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": False
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=120.0)
            response.raise_for_status()
            data = response.json()
        
        message = data["choices"][0]["message"]
        return {
            "content": message.get("content", ""),
            "tool_calls": message.get("tool_calls"),
            "model": model,
            "provider": "local",
            "usage": data.get("usage", {})
        }
    
    def get_available_providers(self) -> List[str]:
        """Get list of available LLM providers"""
        return list(self.clients.keys())
