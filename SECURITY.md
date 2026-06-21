# EL Concierge Security & Privacy Posture (SECURITY.md)

This document outlines the security, safety, and privacy architecture of the EL Concierge Multi-Agent System.

## Privacy Posture

1. **Local-First Session State**: All agent conversation histories, intermediate plans, and session context are maintained in local memory or a local SQLite instance. No raw session data is sent to external servers unless explicitly required for tool execution.
2. **Data Minimization**: Personal data is excluded from system prompts, classifier prompts, and audit logs. Only the minimum necessary payload is passed to LLM generation requests.
3. **Secrets Isolation**: All sensitive credentials (Gemini API keys, Supabase URLs, keys, user identifiers) are loaded from `.env` via `load_dotenv(override=True)` and are never hardcoded in source files.
4. **Explicit Human-in-the-Loop (HITL)**: All write, send, and delete actions are blocked deterministically by safety filters until explicit confirmation is provided by the user.

---

## Implemented Security Controls

We have implemented three core guardrails using a single, reusable **ADK Plugin** ([SecurityPolicyPlugin](file:///c:/Users/HP/OneDrive/Documents/EL%20(EasyLife)_AiAgent/el/plugins/security_plugin.py)). 

> [!NOTE]
> **Recommended Pattern**: Moving policy checks into an ADK Plugin is the recommended pattern over copy-pasting callbacks per-agent, as it globally registers rules across all sub-agents in the ADK Runner pipeline.

### 1. Input Guardrail (`before_model_callback`)
- **Fast safety classifier**: Runs user queries through a cheap, fast screen via `gemini-2.5-flash`.
- **Injection & Jailbreak Block**: Identifies prompt injection, harmful content, or off-topic requests (e.g., trying to use the concierge as a coding tutor or math solver).
- **Short-circuiting**: Returns a safe, standard refusal `LlmResponse` to halt execution before the request ever reaches target specialist agents.

### 2. Tool-Call Policy (`before_tool_callback`)
- **HITL Deletion Confirmation**: Any call to `delete_task` or `delete_event` is blocked. The plugin returns a `"Confirmation required..."` dict response to the model, which passes it to the user. Only when the user responds with `"yes"` or `"confirm"` in their next turn is the tool call allowed to execute.
- **Tenant Isolation**: Inspects `user_id` arguments in all tool calls and asserts that they match the context `user_id` context. Any mismatch immediately yields a `Permission denied` error.
- **Deletions Capping**: Restricts batch deletes to a cap of `1` item at a time.

### 3. Output Sanitization & Audit (`after_model_callback`)
- **PII Redaction**: Regular expressions redact standard email patterns and phone numbers to `[REDACTED_EMAIL]` and `[REDACTED_PHONE]` before they are logged or displayed.
- **Disclaimer Appending**: Intercepts draft messages (from agents like CommsAgent) and appends a standard warning: `*(Draft — review before sending)*`.
- **Audit Logging**: Emits clean audit logs tracing which agent generated what output, facilitating compliance monitoring.
