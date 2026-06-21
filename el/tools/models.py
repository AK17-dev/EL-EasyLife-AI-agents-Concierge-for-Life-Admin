import os
from functools import cached_property
from google.adk.models import Gemini

class RobustGemini(Gemini):
    """Gemini integration with transparent fallback when the primary model fails or is exhausted."""
    
    async def generate_content_async(self, llm_request, stream: bool):
        # Detect initial model from request or class model
        initial_model = llm_request.model or self.model
        
        try:
            async for response in super().generate_content_async(llm_request, stream):
                yield response
            return
        except Exception as e:
            err_msg = str(e)
            is_429 = "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "ResourceExhausted" in err_msg
            is_503 = "503" in err_msg or "UNAVAILABLE" in err_msg or "unavailable" in err_msg.lower()
            
            # Fall back for any 429 rate limit/quota or 503 demand spike
            # Avoid falling back if we are already using the fallback model to prevent infinite loop
            if (is_429 or is_503) and "gemini-flash-lite-latest" not in str(initial_model):
                fallback_model = "models/gemini-flash-lite-latest"
                print(f"\n[RobustGemini] Model '{initial_model}' failed (429/503). Falling back to '{fallback_model}'...")
                
                orig_self_model = self.model
                self.model = fallback_model
                llm_request.model = fallback_model
                try:
                    async for response in super().generate_content_async(llm_request, stream):
                        yield response
                    return
                except Exception as fallback_err:
                    print(f"\n[RobustGemini] Fallback model also failed: {fallback_err}")
                    raise fallback_err
                finally:
                    self.model = orig_self_model
            else:
                raise e
