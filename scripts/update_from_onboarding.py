"""
update_from_onboarding.py

Updates the v1 Account Memo with new info from the onboarding call.
Creates v2 memo and a changelog showing what changed.
"""

import json
import sys
from typing import Dict, Any, List, Tuple
from datetime import datetime


class OnboardingUpdater:
    """Compares v1 memo against onboarding transcript and updates accordingly."""
    
    def __init__(self, v1_memo: Dict[str, Any], onboarding_transcript: str):
        self.v1_memo = v1_memo
        self.transcript = onboarding_transcript.lower()
        self.v2_memo = json.loads(json.dumps(v1_memo))  # Deep copy
        self.changelog: List[Dict[str, Any]] = []
    
    def _extract_pattern(self, patterns: List[str]) -> Tuple[bool, str]:
        """Try some patterns, return (found_it, value)."""
        import re
        for pattern in patterns:
            match = re.search(pattern, self.transcript, re.IGNORECASE)
            if match:
                return True, match.group(1).strip()
        return False, ""
    
    def update_company_name(self):
        """Check if they corrected the company name."""
        patterns = [
            r'(?:company|practice)\s*(?:is\s+actually|should\s+be|name\s+is)\s*:?\s*([^.]{3,50})',
            r'correct\s+(?:the\s+)?name\s+(?:to|as)\s+([^.]{3,50})',
        ]
        found, new_value = self._extract_pattern(patterns)
        if found:
            old_value = self.v1_memo.get('company_name')
            if old_value != new_value.title():
                self.v2_memo['company_name'] = new_value.title()
                self.changelog.append({
                    'field': 'company_name',
                    'old_value': old_value,
                    'new_value': new_value.title(),
                    'reason': 'Fixed during onboarding'
                })
    
    def update_business_hours(self):
        """Check for corrected hours."""
        patterns = [
            r'(?:hours|open)\s*(?:are|should\s+be)\s*:?\s*([^.]{5,60})',
            r'(?:change|update)\s+(?:the\s+)?hours\s+(?:to|as)\s+([^.]{5,60})',
        ]
        found, new_value = self._extract_pattern(patterns)
        if found:
            old_value = self.v1_memo.get('business_hours')
            if old_value != new_value:
                self.v2_memo['business_hours'] = new_value
                self.changelog.append({
                    'field': 'business_hours',
                    'old_value': old_value,
                    'new_value': new_value,
                    'reason': 'Updated during onboarding'
                })
    
    def update_office_address(self):
        """Check for corrected address."""
        patterns = [
            r'(?:address|located)\s*(?:is|should\s+be)\s*:?\s*([^.]{10,100})',
            r'(?:the\s+)?address\s+(?:is|at)\s+([^.]{10,100})',
        ]
        found, new_value = self._extract_pattern(patterns)
        if found:
            old_value = self.v1_memo.get('office_address')
            if old_value != new_value:
                self.v2_memo['office_address'] = new_value
                self.changelog.append({
                    'field': 'office_address',
                    'old_value': old_value,
                    'new_value': new_value,
                    'reason': 'Updated during onboarding'
                })
    
    def update_services(self):
        """Look for new services mentioned."""
        service_keywords = {
            'cleaning': 'Routine Cleaning',
            'examination': 'General Examination',
            'consultation': 'Consultation',
            'emergency': 'Emergency Services',
            'root canal': 'Root Canal',
            'filling': 'Fillings',
            'extraction': 'Extractions',
            'whitening': 'Teeth Whitening',
            'implant': 'Dental Implants',
            'crowns': 'Crowns & Bridges',
            'orthodontics': 'Orthodontics',
            'invisalign': 'Invisalign',
            'checkup': 'Routine Checkup',
            'x-ray': 'X-Rays',
        }
        
        current_services = set(self.v1_memo.get('services_supported', []))
        new_services = set()
        
        for keyword, service_name in service_keywords.items():
            if keyword in self.transcript:
                new_services.add(service_name)
        
        # Any new ones we found?
        added_services = new_services - current_services
        if added_services:
            self.v2_memo['services_supported'] = list(current_services | new_services)
            self.changelog.append({
                'field': 'services_supported',
                'old_value': list(current_services),
                'new_value': list(current_services | new_services),
                'reason': f'Added: {", ".join(added_services)}'
            })
    
    def update_emergency_definition(self):
        """Check for emergency definition updates."""
        patterns = [
            r'(?:emergency|urgent)\s*(?:means|is|defined\s+as)\s*:?\s*([^.]{10,200})',
            r'(?:an\s+)?emergency\s+(?:would\s+be|is)\s+when\s+([^.]{10,200})',
        ]
        found, new_value = self._extract_pattern(patterns)
        if found:
            old_value = self.v1_memo.get('emergency_definition')
            if old_value != new_value:
                self.v2_memo['emergency_definition'] = new_value
                self.changelog.append({
                    'field': 'emergency_definition',
                    'old_value': old_value,
                    'new_value': new_value,
                    'reason': 'Updated during onboarding'
                })
    
    def update_routing_rules(self):
        """Check for routing rule updates."""
        import re
        
        # Emergency routing
        patterns = [
            r'(?:emergency|urgent)\s*call[s]?\s*(?:should|go|route)\s*(?:to)?\s*([^.,;]{10,150})',
        ]
        match = re.search(patterns[0], self.transcript, re.IGNORECASE)
        if match:
            new_value = match.group(1).strip()
            old_value = self.v1_memo.get('emergency_routing_rules')
            if old_value != new_value:
                self.v2_memo['emergency_routing_rules'] = new_value
                self.changelog.append({
                    'field': 'emergency_routing_rules',
                    'old_value': old_value,
                    'new_value': new_value,
                    'reason': 'Updated during onboarding'
                })
        
        # Non-emergency routing
        patterns = [
            r'(?:non[-\s]?emergency|routine)\s*call[s]?\s*(?:should|go|route)\s*(?:to)?\s*([^.,;]{10,150})',
        ]
        match = re.search(patterns[0], self.transcript, re.IGNORECASE)
        if match:
            new_value = match.group(1).strip()
            old_value = self.v1_memo.get('non_emergency_routing_rules')
            if old_value != new_value:
                self.v2_memo['non_emergency_routing_rules'] = new_value
                self.changelog.append({
                    'field': 'non_emergency_routing_rules',
                    'old_value': old_value,
                    'new_value': new_value,
                    'reason': 'Updated during onboarding'
                })
    
    def update_integration_constraints(self):
        """Check for integration updates."""
        patterns = [
            r'(?:integrate|use|connect)\s*(?:with|to)\s+([^.]{5,100})',
            r'(?:system|software)\s+(?:is|we\s+use)\s+([^.]{5,50})',
        ]
        found, new_value = self._extract_pattern(patterns)
        if found:
            old_value = self.v1_memo.get('integration_constraints')
            if old_value != new_value:
                self.v2_memo['integration_constraints'] = new_value
                self.changelog.append({
                    'field': 'integration_constraints',
                    'old_value': old_value,
                    'new_value': new_value,
                    'reason': 'Updated during onboarding'
                })
    
    def resolve_questions(self):
        """Mark questions as resolved if onboarding answered them."""
        questions = self.v1_memo.get('questions_or_unknowns', [])
        remaining = []
        
        for question in questions:
            # Simple keyword matching to see if it was addressed
            keywords = question.lower().replace('?', '').split()
            keywords = [k for k in keywords if len(k) > 3]
            
            matches = sum(1 for k in keywords if k in self.transcript)
            if matches < 2:  # Less than 2 matches = probably not answered
                remaining.append(question)
            else:
                self.changelog.append({
                    'field': 'questions_or_unknowns',
                    'old_value': question,
                    'new_value': 'RESOLVED',
                    'reason': 'Answered during onboarding'
                })
        
        self.v2_memo['questions_or_unknowns'] = remaining
    
    def add_notes(self):
        """Add update notes."""
        notes = self.v2_memo.get('notes', [])
        notes.append(f"Updated from onboarding call on {datetime.now().isoformat()}")
        notes.append(f"{len(self.changelog)} field(s) changed")
        self.v2_memo['notes'] = notes
    
    def update(self) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """Run the full update and return v2 memo + changelog."""
        self.update_company_name()
        self.update_business_hours()
        self.update_office_address()
        self.update_services()
        self.update_emergency_definition()
        self.update_routing_rules()
        self.update_integration_constraints()
        self.resolve_questions()
        self.add_notes()
        
        return self.v2_memo, self.changelog


def generate_changelog_markdown(changelog: List[Dict[str, Any]]) -> str:
    """Turn the changelog into a nice markdown doc."""
    lines = [
        "# What Changed (v1 → v2)",
        "",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
    ]
    
    if not changelog:
        lines.append("No changes found.")
        return '\n'.join(lines)
    
    lines.append(f"**{len(changelog)} changes**")
    lines.append("")
    
    for i, entry in enumerate(changelog, 1):
        lines.append(f"### {i}. {entry['field']}")
        lines.append("")
        lines.append(f"**Before:** `{entry['old_value']}`")
        lines.append("")
        lines.append(f"**After:** `{entry['new_value']}`")
        lines.append("")
        lines.append(f"*{entry['reason']}*")
        lines.append("")
    
    return '\n'.join(lines)


def update_from_onboarding(
    v1_memo_path: str,
    onboarding_transcript_path: str,
    v2_output_path: str = None,
    changelog_path: str = None
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Main entry point - update v1 memo using onboarding transcript."""
    # Load v1
    with open(v1_memo_path, 'r', encoding='utf-8') as f:
        v1_memo = json.load(f)
    
    # Load onboarding transcript
    with open(onboarding_transcript_path, 'r', encoding='utf-8') as f:
        transcript = f.read()
    
    # Do the update
    updater = OnboardingUpdater(v1_memo, transcript)
    v2_memo, changelog = updater.update()
    
    # Save if paths provided
    if v2_output_path:
        with open(v2_output_path, 'w', encoding='utf-8') as f:
            json.dump(v2_memo, f, indent=2)
    
    if changelog_path:
        md_content = generate_changelog_markdown(changelog)
        with open(changelog_path, 'w', encoding='utf-8') as f:
            f.write(md_content)
    
    return v2_memo, changelog


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python update_from_onboarding.py <v1_memo.json> <onboarding.txt> [v2_memo.json] [changelog.md]")
        sys.exit(1)
    
    v1_file = sys.argv[1]
    transcript_file = sys.argv[2]
    v2_file = sys.argv[3] if len(sys.argv) > 3 else None
    changelog_file = sys.argv[4] if len(sys.argv) > 4 else None
    
    memo, changelog = update_from_onboarding(v1_file, transcript_file, v2_file, changelog_file)
    
    print(f"Updated {len(changelog)} fields")
    if v2_file:
        print(f"v2 memo: {v2_file}")
    if changelog_file:
        print(f"changelog: {changelog_file}")
