# Clara Automation

This tool automates the tedious work of converting call transcripts into structured configuration files for Retell AI voice agents. Instead of manually extracting information from demo and onboarding calls, the pipeline processes transcripts and generates ready-to-use agent specifications.

## What It Does (The Short Version)

You feed it two transcripts:
1. **Demo call** - that first sales/discovery call
2. **Onboarding call** - the detailed setup call

And it spits out ready-to-use Retell AI configuration files. Two versions:
- **v1** - from the demo (quick & dirty, might have gaps)
- **v2** - from onboarding (the real deal, with a changelog showing what changed)

## The Zero-Cost Thing

Look, I'm not made of money and APIs add up fast. So this whole thing runs on pure Python - no OpenAI calls, no transcription services, nothing that bills you monthly. 

I literally just copy-pasted transcripts from Fireflies (or whatever you're using) into text files. Old school? Yeah. But it works and costs exactly $0.

If you need to, you can take the generated JSON and just import it into Retell's dashboard manually. No API keys to manage.

## How the Folders Are Laid Out

```
clara-automation/
├── dataset/
│   ├── demo_calls/              # Drop your demo transcripts here
│   └── onboarding_calls/        # Drop onboarding transcripts here
│
├── outputs/
│   └── accounts/
│       └── {account_id}/        # One folder per client/practice
│           ├── v1/              # First pass (demo data)
│           │   ├── memo.json    # All the extracted info
│           │   └── agent_spec.json  # The actual Retell config
│           └── v2/              # Final version (onboarding data)
│               ├── memo.json
│               ├── agent_spec.json
│               └── changelog.md # What changed from v1→v2
│
├── scripts/
│   ├── normalize_transcript.py  # Cleans up messy transcripts
│   ├── extract_account_data.py  # Pulls out the good stuff
│   ├── generate_agent_spec.py   # Makes the Retell config
│   ├── update_from_onboarding.py  # Updates v1 with new info
│   └── run_pipeline.py          # Just run this and it does everything
│
├── workflows/
│   └── workflow_description.md  # If you want to understand the flow
│
└── README.md                    # You're reading it
```

## How It Actually Works

### Demo Call Flow (v1)

1. Grabs your transcript from `dataset/demo_calls/`
2. Strips out all the crap - timestamps, "Speaker 1:", weird formatting
3. Uses regex patterns (yeah, I know, but it's free) to pull out:
   - Company name, address, hours
   - What services they offer
   - How emergencies should be handled
   - Who to transfer calls to
   - Anything that's missing goes into a "questions" list instead of making stuff up
4. Builds a JSON "memo" with all that info
5. Generates the actual Retell agent config from that memo
6. Saves everything to `outputs/accounts/{id}/v1/`

### Onboarding Call Flow (v2)

Same deal but:
- Loads the v1 memo as a starting point
- Compares it against the onboarding transcript
- Updates anything that changed or was clarified
- Generates changelog showing before/after
- Saves to `outputs/accounts/{id}/v2/`

## Running It

**The easy way - process all accounts at once:**

```bash
cd clara-automation

# Process all accounts in dataset/
python scripts/run_pipeline.py --batch
```

**Process a single account:**

Sample files are included - you can run this immediately:

```bash
cd clara-automation

python scripts/run_pipeline.py \
  dataset/demo_calls/bens_electric.txt \
  dataset/onboarding_calls/bens_electric.txt \
  --account-id bens_electric
```

That's it. Check `outputs/accounts/` and you'll see folders for each account with v1/ and v2/ subfolders containing all your files.

**If you want to run steps manually (for debugging or whatever):**

```bash
# Just clean up a transcript
python scripts/normalize_transcript.py messy_transcript.txt clean.txt

# Extract account info from cleaned transcript  
python scripts/extract_account_data.py clean.txt memo.json

# Generate the Retell config
python scripts/generate_agent_spec.py memo.json agent.json --version v1

# Update from onboarding call
python scripts/update_from_onboarding.py \
  v1/memo.json \
  onboarding.txt \
  v2/memo.json \
  v2/changelog.md
```

## What Your Transcripts Should Look Like

Just plain text files. The script handles:
- Timestamps like `[00:01:23]` or `1:23 PM`
- Speaker labels like `Agent:` or `Speaker 1:`
- Weird formatting artifacts from transcription services

Example:
```
[00:00:15] Sales Rep: Hi, this is the demo for Bright Smiles Dental.
[00:00:30] Client: Yes, we're located at 123 Main Street.
[00:01:15] Sales Rep: What are your business hours?
[00:01:20] Client: We're open Monday through Friday, 9 AM to 5 PM.
```

Throw them in:
- `dataset/demo_calls/{whatever}_demo.txt`
- `dataset/onboarding_calls/{whatever}_onboarding.txt`

## What You Get Out

### Account Memo (memo.json)

Think of this as the source of truth for everything we know about this account:

```json
{
  "account_id": "bright-smiles-dental",
  "company_name": "Bright Smiles Dental",
  "business_hours": "Monday through Friday, 9 AM to 5 PM",
  "office_address": "123 Main Street",
  "services_supported": ["Routine Cleaning", "Emergency Services", "Fillings"],
  "emergency_definition": "Severe pain, bleeding, or knocked-out tooth",
  "emergency_routing_rules": "Transfer to Dr. Johnson's cell",
  "non_emergency_routing_rules": "Take message for front desk",
  "call_transfer_rules": "Transfer to on-call provider for emergencies",
  "integration_constraints": "Use with existing Dentrix system",
  "after_hours_flow_summary": null,
  "office_hours_flow_summary": null,
  "questions_or_unknowns": ["What is the office phone number?"],
  "notes": ["Extracted from demo call transcript", "Timestamp auto-generated"]
}
```

Note the `questions_or_unknowns` - if we couldn't find something in the transcript, it goes here instead of us guessing. No made-up data.

### Agent Spec (agent_spec.json)

This is what you'd actually feed into Retell (or copy-paste into their dashboard):

```json
{
  "agent_name": "Clara - Bright Smiles Dental Assistant",
  "voice_style": {
    "tone": "Professional, warm, and welcoming",
    "pace": "Moderate, clear articulation",
    "personality": "Helpful, patient, empathetic"
  },
  "system_prompt": "You are Clara, an AI voice assistant for Bright Smiles Dental...",
  "key_variables": { ... },
  "call_transfer_protocol": { ... },
  "fallback_protocol": { ... },
  "version": "v1"
}
```

The system prompt includes:
- **Office hours flow**: Greeting → ask purpose → collect info → route/transfer → confirm → close
- **After-hours flow**: Greeting → emergency check → route or collect details → close

### Changelog (changelog.md)

If you ran the onboarding pipeline, you get a markdown file showing exactly what changed between v1 and v2. Useful for checking that corrections were captured properly.

## Retell Agent Setup

The pipeline generates a **Retell Agent Draft Spec JSON** (`agent_spec.json`) rather than calling the Retell API directly. This keeps the system zero-cost - no API calls, no paid integrations.

Here's how to manually configure your Retell agent using the generated spec:

### Step 1: Create a Retell Account

- Go to [retellai.com](https://www.retellai.com) and sign up
- Complete the onboarding to access the dashboard

### Step 2: Open the Agents Dashboard

- From the Retell dashboard, click on "Agents" in the sidebar
- You'll see your existing agents (if any)

### Step 3: Create a New Agent

- Click "Create Agent"
- Give it a name (the spec suggests: `Clara - {Company Name} Assistant`)
- Select a voice that matches the tone in your spec

### Step 4: Copy the System Prompt

Open the generated `agent_spec.json` file and copy the `system_prompt` value. Paste it into the "System Prompt" field in Retell.

The prompt includes:
- Practice information (name, address, hours)
- Office hours call flow
- After-hours emergency handling
- Tone and style guidelines

### Step 5: Configure Business Variables

Set up the key variables from your `agent_spec.json`:

| Variable | Where to Set in Retell | Example Value |
|----------|----------------------|---------------|
| `practice_name` | Agent name or in prompt | "Bright Smiles Dental" |
| `business_hours` | System prompt or function | "Monday-Friday 9am-5pm" |
| `office_address` | System prompt | "123 Main Street" |
| `emergency_definition` | System prompt | "Severe pain, bleeding, knocked-out tooth" |

### Step 6: Configure Call Transfer Protocol

In Retell's "Functions" or "Transfer" settings:

1. **Emergency Transfer**:
   - Target: On-call provider number from your spec
   - Timeout: 30 seconds (per spec)
   - Fallback: Take message for urgent callback

2. **Routine Transfer**:
   - Target: Front desk/reception number
   - Timeout: 20 seconds
   - Fallback: Take message for callback

### Step 7: Test the Agent

- Use Retell's built-in phone number or connect your own
- Make a test call
- Try different scenarios: routine inquiry, emergency, after-hours
- Adjust the prompt if needed based on test results

### Why Manual Setup?

This manual step exists because:
- **Zero-cost constraint**: No API calls means no API costs
- **No API keys needed**: You don't need to manage Retell credentials in the pipeline
- **Human review**: You can review and tweak the generated spec before deploying
- **Safety**: Prevents accidental overwrites of live agent configurations

Once configured, the agent runs entirely within Retell's infrastructure. The pipeline just gives you the properly formatted configuration to paste in.

## Cool, But What Are the Limitations?

Let's be real about what this thing can and can't do:

1. **It's regex-based** - not AI magic. If someone says "we're open when the sun's up" instead of "9 AM to 5 PM", this won't catch it. It looks for patterns.

2. **No real "understanding"** - it can't infer stuff. If they mention "root canals" it'll tag that as a service, but it won't connect that to "endodontics" unless both are in the keyword list.

3. **English only right now** - the patterns are built for English transcripts.

4. **First match wins** - if someone mentions two different addresses, it'll grab the first one and ignore the second.

5. **Services are hardcoded** - there's a list of keywords it looks for. If you do something weird/niche, add it to the list in `extract_account_data.py`.

## Future Stuff (Maybe)

Things that would be nice but I haven't needed yet:

- More regex patterns for weird transcript formats
- Confidence scores ("we found this address but we're only 60% sure it's right")
- Built-in validation ("wait, this says they're open 25 hours a day")
- Support for other languages
- Actually using the Retell API to push configs directly (would need API keys though)

## One Last Thing

This is built for people who:
- Are tired of manual data entry from transcripts
- Don't want to pay for AI APIs to process transcripts
- Are okay with "good enough" extraction that's free vs "perfect" extraction that costs money
- Want an audit trail (the changelog) of what changed between demo and onboarding

If you need 99.9% accuracy and have budget for it, yeah, use an LLM. This is the scrappy, zero-budget alternative that still saves you hours of work.

---

*Built with Python, regex, and stubbornness.*
