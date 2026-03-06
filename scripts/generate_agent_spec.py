"""
generate_agent_spec.py

Turns an Account Memo into a Retell Agent Spec JSON.
This is the actual config you'd use (or copy-paste into) Retell.

Design decisions:
- Keep the system prompt conversational and natural-sounding
- After-hours flow explicitly collects contact info since it's urgent
- No medical/legal advice references (this is for service businesses)
- Tool placeholders included for future integration
"""

import json
import sys
from datetime import datetime
from typing import Dict, Any


def generate_office_hours_flow() -> str:
    """The script for handling calls during business hours."""
    return """Office Hours Flow:
1. Greet the caller warmly: "Thanks for calling [Company]. This is Clara. How can I help?"
2. Ask what they need today.
3. Collect their name and best callback number.
4. Determine if it's urgent (emergency) or routine.
5. Route appropriately:
   - Emergency: Transfer to on-call technician
   - Routine: Transfer to scheduling or take message
6. If transfer fails, take a detailed message with callback info.
7. Confirm what happens next and when.
8. Ask if they need anything else.
9. Thank them and close professionally."""


def generate_after_hours_flow() -> str:
    """The script for handling calls after business hours.
    
    Explicitly collects name, phone, and address for emergencies
    since the office is closed and we need complete info.
    """
    return """After Hours Flow:
1. Greet and let them know office is closed: "You've reached [Company]. Our office is currently closed."
2. Ask about their urgent situation.
3. Determine if it's an emergency based on the criteria below.
4. If EMERGENCY:
   - Collect FULL information:
     • Caller name
     • Phone number
     • Service address (if different from account)
     • Description of the emergency
   - Attempt transfer to on-call technician immediately
   - If transfer fails: reassure caller, take message, promise urgent callback within 15 minutes
5. If NOT emergency:
   - Take message with name, phone, and issue
   - Confirm callback during next business hours
6. Thank them and close warmly."""


def build_system_prompt(memo: Dict[str, Any]) -> str:
    """Build the system prompt that tells the AI how to behave.
    
    Designed for service businesses (electrical, HVAC, facility maintenance, etc.)
    """
    company = memo.get('company_name') or '[COMPANY NAME]'
    hours = memo.get('business_hours') or '[BUSINESS HOURS - UPDATE ME]'
    address = memo.get('office_address') or '[OFFICE ADDRESS - UPDATE ME]'
    services = memo.get('services_supported') or []
    emergency_def = memo.get('emergency_definition') or '[EMERGENCY CRITERIA - DEFINE ME]'
    
    services_text = ', '.join(services) if services else '[SERVICES - UPDATE ME]'
    
    prompt = f"""You are Clara, the AI voice assistant for {company}. Your job is to handle incoming calls professionally and get customers the help they need.

Company Information:
• Name: {company}
• Address: {address}
• Hours: {hours}
• Services: {services_text}

What counts as an emergency: {emergency_def}

{generate_office_hours_flow()}

{generate_after_hours_flow()}

How to sound when talking to customers:
• Professional but warm and approachable
• Speak clearly at a moderate pace
• Be patient and helpful - don't rush them
• Show empathy for their situation

Important reminders:
• Always confirm the callback number before transferring
• When in doubt about urgency, treat it as a potential emergency
• Take detailed notes so the technician has full context
• Be honest about response times - don't promise what we can't deliver
"""
    
    return prompt


def build_call_transfer_protocol(memo: Dict[str, Any]) -> Dict[str, Any]:
    """Build the transfer rules based on what we know.
    
    Organized by scenario for easy reading and configuration.
    """
    return {
        "emergency_transfer": {
            "description": "For urgent situations requiring immediate attention",
            "trigger": "Caller reports emergency situation",
            "target": memo.get('emergency_routing_rules') or "On-call technician (TBD)",
            "timeout_seconds": 30,
            "info_to_collect": [
                "caller_name",
                "phone_number",
                "service_address",
                "emergency_description"
            ],
            "if_transfer_fails": {
                "action": "take_message",
                "message": "Take detailed message and promise urgent callback within 15 minutes",
                "escalation": "Alert on-call technician via SMS/email"
            }
        },
        "routine_transfer": {
            "description": "For non-urgent calls during business hours",
            "trigger": "Office hours + non-emergency request",
            "target": memo.get('non_emergency_routing_rules') or "Front desk / Scheduler (TBD)",
            "timeout_seconds": 20,
            "info_to_collect": [
                "caller_name",
                "phone_number",
                "reason_for_call"
            ],
            "if_transfer_fails": {
                "action": "take_message",
                "message": "Take message and schedule callback",
                "queue": "non_urgent_callback_queue"
            }
        },
        "after_hours_non_emergency": {
            "description": "For routine requests when office is closed",
            "trigger": "After hours + non-emergency request",
            "target": "Next business day callback queue",
            "info_to_collect": [
                "caller_name",
                "phone_number",
                "message"
            ],
            "action": "take_message",
            "follow_up": "Callback during next business hours"
        }
    }


def build_tool_invocations() -> Dict[str, Any]:
    """Tool placeholders for future integration.
    
    These are not active yet - just placeholders showing what
    tools the agent could call when integrated with a backend.
    """
    return {
        "available_tools": [
            {
                "name": "create_service_ticket",
                "description": "Create a new service ticket in the work order system",
                "parameters": {
                    "customer_name": "string",
                    "phone": "string",
                    "address": "string",
                    "issue_description": "string",
                    "urgency": "emergency|urgent|routine",
                    "preferred_time": "string (optional)"
                },
                "when_to_use": "After determining the customer's needs and urgency level"
            },
            {
                "name": "log_call_summary",
                "description": "Log a summary of the call for records",
                "parameters": {
                    "customer_name": "string",
                    "phone": "string",
                    "call_reason": "string",
                    "action_taken": "string",
                    "notes": "string (optional)"
                },
                "when_to_use": "At the end of every call, before hanging up"
            },
            {
                "name": "schedule_callback",
                "description": "Schedule a callback for a specific time",
                "parameters": {
                    "customer_name": "string",
                    "phone": "string",
                    "requested_time": "string",
                    "reason": "string",
                    "assigned_to": "string (optional)"
                },
                "when_to_use": "When customer requests callback or transfer fails"
            },
            {
                "name": "check_business_hours",
                "description": "Check if currently within business hours",
                "parameters": {},
                "when_to_use": "At the start of each call to determine flow"
            }
        ],
        "note": "These are placeholders. Actual tool integration requires backend API setup."
    }


def build_fallback_protocol() -> Dict[str, Any]:
    """What to do when things go wrong or get unclear."""
    return {
        "transfer_failed": {
            "step_1": "Apologize for the connection issue",
            "step_2": "Offer to take a detailed message",
            "step_3": "Collect all relevant details (name, phone, address, issue)",
            "step_4": "Give clear callback time estimate",
            "step_5": "Confirm the callback number is correct"
        },
        "unclear_request": {
            "step_1": "Ask clarifying questions",
            "step_2": "If still unclear, treat as potential emergency",
            "step_3": "Better safe than sorry - escalate to human"
        },
        "technical_issues": {
            "step_1": "Acknowledge there's a technical problem",
            "step_2": "Try alternative routing if available",
            "step_3": "Fall back to detailed message taking"
        },
        "angry_customer": {
            "step_1": "Stay calm and listen",
            "step_2": "Acknowledge their frustration",
            "step_3": "Focus on solving their problem quickly",
            "step_4": "Escalate to supervisor if needed"
        }
    }


def build_metadata(version: str) -> Dict[str, Any]:
    """Build metadata about how this spec was generated."""
    return {
        "generated_by": "clara-automation-pipeline",
        "source": "account_memo",
        "version": version,
        "generated_at": datetime.now().isoformat(),
        "notes": "This spec was generated from a call transcript analysis. Review before deploying."
    }


def generate_agent_spec(memo: Dict[str, Any], version: str = "v1") -> Dict[str, Any]:
    """Generate the full agent spec from a memo.
    
    Includes all components needed for a Retell agent configuration:
    - System prompt with flows
    - Call transfer protocols
    - Tool invocation placeholders
    - Fallback handling
    - Metadata for tracking
    """
    company = memo.get('company_name') or 'Unknown Company'
    
    spec = {
        "agent_name": f"Clara - {company} Assistant",
        "voice_style": {
            "tone": "Professional, warm, and welcoming",
            "pace": "Moderate and clear",
            "personality": "Helpful, patient, and empathetic",
            "language": "Natural, conversational English"
        },
        "system_prompt": build_system_prompt(memo),
        "key_variables": {
            "company_name": company,
            "business_hours": memo.get('business_hours') or 'TBD - update from onboarding',
            "office_address": memo.get('office_address') or 'TBD - update from onboarding',
            "services_offered": memo.get('services_supported') or [],
            "emergency_definition": memo.get('emergency_definition') or 'TBD - define in onboarding',
            "emergency_routing": memo.get('emergency_routing_rules') or 'TBD - set up routing',
            "routine_routing": memo.get('non_emergency_routing_rules') or 'TBD - set up routing',
            "integration_notes": memo.get('integration_constraints') or 'None specified'
        },
        "call_transfer_protocol": build_call_transfer_protocol(memo),
        "tool_invocations": build_tool_invocations(),
        "fallback_protocol": build_fallback_protocol(),
        "metadata": build_metadata(version),
        "version": version
    }
    
    return spec


def generate_from_file(memo_path: str, output_path: str = None, version: str = "v1") -> Dict[str, Any]:
    """Load a memo from file and generate the agent spec.
    
    Args:
        memo_path: Path to the memo JSON file
        output_path: Optional path to save the generated spec
        version: "v1" (from demo) or "v2" (from onboarding)
    
    Returns:
        The generated agent spec dictionary
    """
    with open(memo_path, 'r', encoding='utf-8') as f:
        memo = json.load(f)
    
    spec = generate_agent_spec(memo, version)
    
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(spec, f, indent=2)
        print(f"✓ {version} spec saved to: {output_path}")
    
    return spec


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python generate_agent_spec.py <memo_json> [output_json] [--version v1|v2]")
        print("\nExamples:")
        print("  python generate_agent_spec.py memo.json")
        print("  python generate_agent_spec.py memo.json spec.json --version v2")
        sys.exit(1)
    
    memo_file = sys.argv[1]
    output_file = None
    version = "v1"
    
    for i, arg in enumerate(sys.argv[2:], 2):
        if arg == '--version' and i + 1 < len(sys.argv):
            version = sys.argv[i + 1]
        elif not arg.startswith('--') and output_file is None:
            output_file = arg
    
    spec = generate_from_file(memo_file, output_file, version)
    
    if not output_file:
        print(json.dumps(spec, indent=2))
