# How Clara Actually Works (The Workflow)

So you wanna know what's happening under the hood? Cool. Here's the whole flow from raw transcript → working Retell config.

## The Big Picture

There are basically two passes:

1. **Demo Call** → v1 config (quick first draft)
2. **Onboarding Call** → v2 config (the real thing, with a changelog)

Each pass does: clean up transcript → extract data → generate config files.

---

## Phase 1: Demo Call → v1

### Step 1: Clean the Transcript

Your raw transcript probably looks something like:

```
[00:00:15] Sales Rep: Hi, this is the demo for Bright Smiles Dental.
[00:00:30] Client: Yes, we're located at 123 Main Street.
[00:01:15] Sales Rep: What are your business hours?
```

We strip all that timestamp/speaker junk out and just keep the actual conversation text. Way easier to parse.

**Script**: `normalize_transcript.py`

### Step 2: Extract the Good Stuff

Now we run regex patterns over the cleaned text to pull out:

- Company name (looks for patterns like "we're [Company Name] Dental")
- Business hours ("open 9 to 5", "Monday-Friday 8am-6pm", etc.)
- Address (anything that looks like a street address)
- Services offered (keyword matching - "cleaning", "fillings", "emergency", etc.)
- Emergency definitions (how do they decide what's urgent?)
- Call routing rules (who gets emergency calls vs routine calls)
- Any integrations they mentioned (CRM systems, etc.)

If we can't find something, it goes into a `questions_or_unknowns` array instead of us making it up.

**Script**: `extract_account_data.py`  
**Output**: `memo.json` - basically a structured dump of everything we learned

### Step 3: Generate the Retell Config

Take that memo and turn it into an actual agent spec:

- **agent_name**: "Clara - [Company] Assistant"
- **voice_style**: Professional, warm, etc.
- **system_prompt**: The big one - includes office hours flow and after-hours flow
- **key_variables**: All the extracted data plugged in
- **call_transfer_protocol**: Who gets what calls and when
- **fallback_protocol**: What to do when transfers fail

**Script**: `generate_agent_spec.py`  
**Output**: `agent_spec.json`

The system prompt is basically a script for the AI receptionist that covers:

**Office Hours:**
1. Greet the caller
2. Ask what they need
3. Get their name and number
4. Figure out if it's emergency or routine
5. Transfer them or take a message
6. Wrap up nicely

**After Hours:**
1. Greet and mention you're closed
2. Ask if it's an emergency
3. If yes: collect info, try to transfer to on-call, reassure if it fails
4. If no: take a message, tell them when you're open next
5. Close out

---

## Phase 2: Onboarding Call → v2

Same deal as Phase 1, but now we're comparing against v1 and tracking changes.

### Step 1: Clean the Onboarding Transcript

Same normalization as before.

### Step 2: Load v1 Memo and Compare

We load up the memo from Phase 1 and see what the onboarding call adds or corrects.

**Script**: `update_from_onboarding.py`

What it does:
- Looks for updated info (corrected hours, different address, etc.)
- Checks if any of the "unknowns" from v1 got answered
- Tracks every single change with old value → new value

**Rules we follow:**
- Only update if onboarding explicitly says something different
- Don't overwrite with null unless we're clearing a field
- Log the reason for every change

**Output**: `v2/memo.json`

### Step 3: Generate v2 Agent Spec

Same process as v1, but with the corrected data.

**Output**: `v2/agent_spec.json`

### Step 4: Create the Changelog

This is the audit trail showing exactly what changed:

```markdown
# Account Memo Changelog

### 1. business_hours
**Old:** `Monday-Friday 9am-5pm`  
**New:** `Monday-Friday 8am-6pm`  
**Why:** They corrected the hours during onboarding

### 2. emergency_routing_rules
**Old:** `Transfer to on-call provider (TBD)`  
**New:** `Transfer to Dr. Johnson's cell: 555-0123`  
**Why:** Provided specific contact info in onboarding call
```

**Output**: `v2/changelog.md`

---

## Quick Reference

| What You Run | What It Does | What You Get |
|--------------|--------------|--------------|
| Demo transcript | Clean → Extract → Generate | v1/memo.json + v1/agent_spec.json |
| Onboarding transcript | Clean → Compare/Update → Generate + Log | v2/memo.json + v2/agent_spec.json + changelog.md |

## Running the Whole Thing at Once

```bash
python scripts/run_pipeline.py \
  dataset/demo_calls/acme_dental.txt \
  dataset/onboarding_calls/acme_dental.txt \
  --account-id acme_dental
```

That runs both phases back-to-back and dumps everything in `outputs/accounts/acme_dental/`.

## v1 vs v2: What's the Difference?

| | v1 | v2 |
|---|---|---|
| **Based on** | Demo call (discovery) | Onboarding call (setup) |
| **Completeness** | Probably has gaps | Should have most info |
| **Accuracy** | Best guess | Corrected & confirmed |
| **Use case** | Quick first draft | Production config |

The changelog is useful because:
- You can verify corrections were captured
- Shows stakeholders what changed
- Helps you spot patterns (maybe demo calls always underestimate hours?)

---

That's pretty much it. Transcript → clean data → memo → agent spec. Do it twice and track the changes.
