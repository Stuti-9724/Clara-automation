"""
extract_account_data.py

Pulls useful info out of demo call transcripts using regex patterns.
Creates an Account Memo JSON - basically a structured dump of what we learned.
Only grabs stuff that's actually mentioned - no guessing.
"""

import json
import re
import sys
from typing import Dict, List, Any, Optional


class AccountDataExtractor:
    """Extracts account info from transcripts using regex patterns."""
    
    def __init__(self, transcript: str):
        self.transcript = transcript.lower()
        self.memo: Dict[str, Any] = {}
        self.questions: List[str] = []
        self.notes: List[str] = []
    
    def _extract_pattern(self, patterns: List[str], text: str) -> Optional[str]:
        """Try a bunch of patterns, return first match we find."""
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
    
    def extract_account_id(self) -> Optional[str]:
        """Grab account ID if they mentioned one."""
        patterns = [
            r'account\s*(?:id|number|#)\s*(?:is|:)?\s*([a-z0-9\-]+)',
            r'account\s*([a-z0-9\-]{3,})',
        ]
        return self._extract_pattern(patterns, self.transcript)
    
    def extract_company_name(self) -> Optional[str]:
        """Pull out the company/practice name."""
        patterns = [
            r'(?:company|business|practice|firm|office)\s*(?:name\s*(?:is|:)?\s*|called\s+)([^.,;]+)',
            r'this\s+is\s+([^.,;]+)\s+(?:dental|medical|legal|office|practice)',
            r'([^.,;]{3,50})\s+(?:dental|medical|legal)\s+(?:office|practice|group)',
        ]
        result = self._extract_pattern(patterns, self.transcript)
        if result:
            # Clean up and title case it
            return result.strip().title()
        return None
    
    def extract_business_hours(self) -> Optional[str]:
        """Find when they're open."""
        patterns = [
            r'(?:open|hours|business hours)\s*(?:are|:)?\s*([^.,;]{5,50})',
            r'(?:from|between)\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s*(?:to|-)\s*\d{1,2}(?::\d{2})?\s*(?:am|pm)?)',
            r'(monday|tuesday|wednesday|thursday|friday)\s*(?:through|to|thru)\s*(monday|tuesday|wednesday|thursday|friday)\s*([^.,;]{5,30})',
        ]
        return self._extract_pattern(patterns, self.transcript)
    
    def extract_office_address(self) -> Optional[str]:
        """Get their address if they said it."""
        patterns = [
            r'(?:located|address)\s*(?:at|is|:)?\s*([^.,;]{10,100})',
            r'(?:office|practice)\s*(?:is|at)\s+((?:\d+\s+)?[^.,;]{10,100}(?:street|st|avenue|ave|road|rd|boulevard|blvd|drive|dr|lane|ln))',
        ]
        return self._extract_pattern(patterns, self.transcript)
    
    def extract_services_supported(self) -> List[str]:
        """Look for services they mentioned offering."""
        services = []
        # Keyword list - if we see the keyword, we tag it with the service name
        service_keywords = [
            ('cleaning', 'Routine Cleaning'),
            ('examination', 'General Examination'),
            ('consultation', 'Consultation'),
            ('emergency', 'Emergency Services'),
            ('root canal', 'Root Canal'),
            ('filling', 'Fillings'),
            ('extraction', 'Extractions'),
            ('whitening', 'Teeth Whitening'),
            ('implant', 'Dental Implants'),
            ('crowns', 'Crowns & Bridges'),
            ('orthodontics', 'Orthodontics'),
            ('invisalign', 'Invisalign'),
            ('checkup', 'Routine Checkup'),
            ('x-ray', 'X-Rays'),
        ]
        
        for keyword, service_name in service_keywords:
            if keyword in self.transcript:
                services.append(service_name)
        
        return services if services else []
    
    def extract_emergency_definition(self) -> Optional[str]:
        """How do they decide what's an emergency?"""
        patterns = [
            r'(?:emergency|urgent)\s*(?:is|means|defined as)\s*([^.,;]{10,200})',
            r'(?:consider|treat)\s+(?:it\s+as\s+an\s+)?emergency\s+(?:when|if)\s*([^.,;]{10,200})',
        ]
        return self._extract_pattern(patterns, self.transcript)
    
    def extract_routing_rules(self) -> Dict[str, Any]:
        """Figure out where calls should go."""
        rules = {
            'emergency_routing_rules': None,
            'non_emergency_routing_rules': None,
            'call_transfer_rules': None
        }
        
        # Emergency routing
        emergency_patterns = [
            r'(?:emergency|urgent)\s*call[s]?\s*(?:should|will|go)\s*([^.,;]{10,150})',
            r'if\s+(?:it\s+is\s+)?(?:an\s+)?emergency[^.,;]{0,50}(?:transfer|send|route|forward)\s*([^.,;]{10,150})',
        ]
        rules['emergency_routing_rules'] = self._extract_pattern(emergency_patterns, self.transcript)
        
        # Non-emergency routing
        non_emergency_patterns = [
            r'(?:non[-\s]?emergency|routine)\s*call[s]?\s*(?:should|will|go)\s*([^.,;]{10,150})',
            r'(?:regular|normal)\s*call[s]?\s*(?:should|will|go)\s*([^.,;]{10,150})',
        ]
        rules['non_emergency_routing_rules'] = self._extract_pattern(non_emergency_patterns, self.transcript)
        
        # Transfer rules
        transfer_patterns = [
            r'(?:transfer|forward)\s*call[s]?\s*(?:to|when|if)\s*([^.,;]{10,150})',
            r'(?:should|can|will)\s+(?:we|you)\s+transfer\s*([^.,;]{10,150})',
        ]
        rules['call_transfer_rules'] = self._extract_pattern(transfer_patterns, self.transcript)
        
        return rules
    
    def extract_integration_constraints(self) -> Optional[str]:
        """Any systems they want to integrate with?"""
        patterns = [
            r'(?:integrate|integration|connect|system)\s*(?:with|to)\s*([^.,;]{10,100})',
            r'(?:use|using)\s+(?:the\s+)?([^.,;]{5,50}(?:system|software|crm|platform))',
        ]
        return self._extract_pattern(patterns, self.transcript)
    
    def extract_flow_summaries(self) -> Dict[str, Optional[str]]:
        """Any specific flow descriptions they mentioned."""
        flows = {
            'after_hours_flow_summary': None,
            'office_hours_flow_summary': None
        }
        
        # After hours
        after_patterns = [
            r'(?:after[-\s]?hours|evening|night|closed)\s*([^.,;]{20,300})',
            r'when\s+(?:we\s+)?(?:are\s+)?closed\s*([^.,;]{20,300})',
        ]
        flows['after_hours_flow_summary'] = self._extract_pattern(after_patterns, self.transcript)
        
        # Office hours
        office_patterns = [
            r'(?:during|when)\s+(?:we\s+)?(?:are\s+)?open\s*([^.,;]{20,300})',
            r'(?:office|business)\s+hours\s*flow\s*([^.,;]{20,300})',
        ]
        flows['office_hours_flow_summary'] = self._extract_pattern(office_patterns, self.transcript)
        
        return flows
    
    def build_questions_list(self):
        """Make a list of stuff we still need to figure out."""
        if not self.memo.get('company_name'):
            self.questions.append("What is the company/practice name?")
        if not self.memo.get('business_hours'):
            self.questions.append("What are the business hours?")
        if not self.memo.get('office_address'):
            self.questions.append("What is the office address?")
        if not self.memo.get('services_supported'):
            self.questions.append("What services does the practice offer?")
        if not self.memo.get('emergency_definition'):
            self.questions.append("How should emergencies be defined?")
        if not self.memo.get('emergency_routing_rules'):
            self.questions.append("How should emergency calls be routed?")
        if not self.memo.get('non_emergency_routing_rules'):
            self.questions.append("How should non-emergency calls be routed?")
    
    def extract(self) -> Dict[str, Any]:
        """Run the full extraction and return the memo."""
        # Generate account ID from company name or use placeholder
        company = self.extract_company_name()
        if company:
            account_id = re.sub(r'[^a-z0-9]', '-', company.lower())
            self.memo['account_id'] = account_id
        else:
            self.memo['account_id'] = 'pending-assignment'
        
        self.memo['company_name'] = company
        self.memo['business_hours'] = self.extract_business_hours()
        self.memo['office_address'] = self.extract_office_address()
        self.memo['services_supported'] = self.extract_services_supported()
        self.memo['emergency_definition'] = self.extract_emergency_definition()
        
        routing = self.extract_routing_rules()
        self.memo.update(routing)
        
        self.memo['integration_constraints'] = self.extract_integration_constraints()
        
        flows = self.extract_flow_summaries()
        self.memo.update(flows)
        
        self.build_questions_list()
        self.memo['questions_or_unknowns'] = self.questions
        
        # Add some notes about the extraction
        self.notes.append(f"Extracted from demo call transcript")
        self.notes.append(f"Extraction date: {self._get_timestamp()}")
        if self.questions:
            self.notes.append(f"{len(self.questions)} items require clarification")
        self.memo['notes'] = self.notes
        
        return self.memo
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()


def extract_from_transcript(transcript_text: str) -> Dict[str, Any]:
    """Main entry point - pass in transcript text, get back memo."""
    extractor = AccountDataExtractor(transcript_text)
    return extractor.extract()


def extract_from_file(input_path: str, output_path: str = None) -> Dict[str, Any]:
    """Extract from file, optionally save to JSON."""
    with open(input_path, 'r', encoding='utf-8') as f:
        transcript = f.read()
    
    memo = extract_from_transcript(transcript)
    
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(memo, f, indent=2)
    
    return memo


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python extract_account_data.py <input_transcript_file> [output_json_file]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    memo = extract_from_file(input_file, output_file)
    
    if not output_file:
        print(json.dumps(memo, indent=2))
    else:
        print(f"Done. Memo saved to: {output_file}")
