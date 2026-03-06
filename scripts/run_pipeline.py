"""
run_pipeline.py

The main script that runs everything. 
Demo call → v1 memo → v1 spec
Onboarding call → v2 memo → v2 spec → changelog

Can process single account or entire dataset.
"""

import os
import sys
import json
import csv
from datetime import datetime
from pathlib import Path

# Import the other scripts
sys.path.insert(0, os.path.dirname(__file__))
from normalize_transcript import normalize_transcript_file, normalize_transcript
from extract_account_data import extract_from_file, extract_from_transcript
from generate_agent_spec import generate_agent_spec, generate_from_file
from update_from_onboarding import update_from_onboarding, generate_changelog_markdown


def ensure_dir(path: str):
    """Make sure the directory exists."""
    Path(path).mkdir(parents=True, exist_ok=True)


def log_task_entry(account_id: str, stage: str, status: str, outputs_base: str = None):
    """
    Log a task entry to the CSV tracker.
    Creates the file with headers if it doesn't exist.
    """
    if outputs_base is None:
        outputs_base = Path(__file__).parent.parent / "outputs"
    
    tracker_path = Path(outputs_base) / "task_tracker.csv"
    ensure_dir(tracker_path.parent)
    
    timestamp = datetime.now().isoformat()
    
    # Check if file exists to determine if we need headers
    file_exists = tracker_path.exists()
    
    with open(tracker_path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['account_id', 'stage', 'timestamp', 'status'])
        writer.writerow([account_id, stage, timestamp, status])


def extract_account_id_from_filename(filename: str) -> str:
    """Extract account_id from filename (e.g., 'bens_electric.txt' → 'bens_electric')."""
    return Path(filename).stem


def find_matching_onboarding(account_id: str, onboarding_dir: Path) -> Path | None:
    """Find the corresponding onboarding transcript for an account."""
    expected_path = onboarding_dir / f"{account_id}.txt"
    if expected_path.exists():
        return expected_path
    return None


def get_all_accounts(demo_calls_dir: Path, onboarding_calls_dir: Path) -> list:
    """
    Scan demo_calls directory and find all accounts with matching onboarding files.
    Returns list of tuples: (account_id, demo_path, onboarding_path).
    """
    accounts = []
    
    if not demo_calls_dir.exists():
        print(f"Error: Demo calls directory not found: {demo_calls_dir}")
        return accounts
    
    if not onboarding_calls_dir.exists():
        print(f"Error: Onboarding calls directory not found: {onboarding_calls_dir}")
        return accounts
    
    # Get all .txt files in demo_calls
    demo_files = list(demo_calls_dir.glob("*.txt"))
    
    for demo_file in sorted(demo_files):
        account_id = extract_account_id_from_filename(demo_file.name)
        onboarding_file = find_matching_onboarding(account_id, onboarding_calls_dir)
        
        if onboarding_file:
            accounts.append((account_id, demo_file, onboarding_file))
        else:
            print(f"  ⚠️  Skipping {account_id}: No matching onboarding transcript found")
    
    return accounts


def run_v1_pipeline(
    demo_transcript_path: str,
    account_id: str = None,
    outputs_base: str = None
) -> dict:
    """
    Run the v1 pipeline: clean transcript → extract data → generate spec.
    """
    print("=" * 50)
    print("V1 PIPELINE - Processing Demo Call")
    print("=" * 50)
    
    # Step 1: Clean up the transcript
    print("\n[1/4] Cleaning transcript...")
    normalized_text = normalize_transcript_file(demo_transcript_path)
    print("   ✓ Done")
    
    # Step 2: Extract account info
    print("\n[2/4] Extracting account data...")
    memo = extract_from_transcript(normalized_text)
    
    # Use provided account_id or generate from company name
    if not account_id:
        account_id = memo.get('account_id', 'unknown-account')
    else:
        memo['account_id'] = account_id
    
    print(f"   ✓ Found: {memo.get('company_name', 'Unknown')}")
    print(f"   ✓ Account ID: {account_id}")
    
    # Step 3: Generate the Retell spec
    print("\n[3/4] Generating v1 agent spec...")
    spec = generate_agent_spec(memo, version="v1")
    print("   ✓ Done")
    
    # Step 4: Save everything
    print("\n[4/4] Saving v1 files...")
    
    if outputs_base is None:
        outputs_base = Path(__file__).parent.parent / "outputs" / "accounts"
    
    v1_dir = Path(outputs_base) / account_id / "v1"
    ensure_dir(v1_dir)
    
    memo_path = v1_dir / "memo.json"
    spec_path = v1_dir / "agent_spec.json"
    
    with open(memo_path, 'w', encoding='utf-8') as f:
        json.dump(memo, f, indent=2)
    
    with open(spec_path, 'w', encoding='utf-8') as f:
        json.dump(spec, f, indent=2)
    
    print(f"   ✓ Memo: {memo_path}")
    print(f"   ✓ Spec: {spec_path}")
    print("\n✓ Demo pipeline complete")
    
    # Log task completion
    log_task_entry(account_id, 'demo_pipeline_completed', 'success', outputs_base)
    
    return {
        'account_id': account_id,
        'memo': memo,
        'spec': spec,
        'memo_path': str(memo_path),
        'spec_path': str(spec_path)
    }


def run_v2_pipeline(
    v1_memo_path: str,
    onboarding_transcript_path: str,
    account_id: str = None,
    outputs_base: str = None
) -> dict:
    """
    Run the v2 pipeline: clean onboarding → update memo → generate v2 spec → changelog.
    """
    print("\n" + "=" * 50)
    print("V2 PIPELINE - Processing Onboarding Call")
    print("=" * 50)
    
    # Step 6: Clean onboarding transcript
    print("\n[6/8] Cleaning onboarding transcript...")
    normalized_onboarding = normalize_transcript_file(onboarding_transcript_path)
    print("   ✓ Done")
    
    # Step 7: Update the memo
    print("\n[7/8] Updating memo with onboarding info...")
    
    # Load v1 memo
    with open(v1_memo_path, 'r', encoding='utf-8') as f:
        v1_memo = json.load(f)
    
    account_id = account_id or v1_memo.get('account_id', 'unknown-account')
    
    # Run the update
    v2_memo, changelog = update_from_onboarding(
        v1_memo_path,
        onboarding_transcript_path,
        v2_output_path=None,  # We'll save manually
        changelog_path=None   # We'll save manually
    )
    
    print(f"   ✓ {len(changelog)} field(s) updated")
    
    # Step 8: Generate v2 spec
    print("\n[8/8] Generating v2 agent spec...")
    v2_spec = generate_agent_spec(v2_memo, version="v2")
    print("   ✓ Done")
    
    # Step 9-10: Save outputs
    print("\n[9-10] Saving v2 files...")
    
    if outputs_base is None:
        outputs_base = Path(__file__).parent.parent / "outputs" / "accounts"
    
    v2_dir = Path(outputs_base) / account_id / "v2"
    ensure_dir(v2_dir)
    
    memo_v2_path = v2_dir / "memo.json"
    spec_v2_path = v2_dir / "agent_spec.json"
    changelog_path = v2_dir / "changelog.md"
    
    with open(memo_v2_path, 'w', encoding='utf-8') as f:
        json.dump(v2_memo, f, indent=2)
    
    with open(spec_v2_path, 'w', encoding='utf-8') as f:
        json.dump(v2_spec, f, indent=2)
    
    # Generate and save changelog
    changelog_md = generate_changelog_markdown(changelog)
    with open(changelog_path, 'w', encoding='utf-8') as f:
        f.write(changelog_md)
    
    print(f"   ✓ Memo: {memo_v2_path}")
    print(f"   ✓ Spec: {spec_v2_path}")
    print(f"   ✓ Changelog: {changelog_path}")
    print("\n✓ Onboarding pipeline complete")
    print("✓ Changelog written")
    
    # Log task completion
    log_task_entry(account_id, 'onboarding_pipeline_completed', 'success', outputs_base)
    
    return {
        'account_id': account_id,
        'memo': v2_memo,
        'spec': v2_spec,
        'changelog': changelog,
        'memo_path': str(memo_v2_path),
        'spec_path': str(spec_v2_path),
        'changelog_path': str(changelog_path)
    }


def run_full_pipeline(
    demo_transcript_path: str,
    onboarding_transcript_path: str,
    account_id: str = None,
    outputs_base: str = None
) -> dict:
    """
    Run the whole thing: v1 then v2.
    """
    print("\n" + "=" * 50)
    print(f"Processing Account: {account_id or 'auto-detect'}")
    print("=" * 50)
    
    # Run v1
    v1_results = run_v1_pipeline(demo_transcript_path, account_id, outputs_base)
    
    # Run v2 using v1's output
    v2_results = run_v2_pipeline(
        v1_results['memo_path'],
        onboarding_transcript_path,
        v1_results['account_id'],
        outputs_base
    )
    
    print("\n" + "=" * 50)
    print("COMPLETION SUMMARY")
    print("=" * 50)
    print(f"\nAccount: {v1_results['account_id']}")
    print(f"✓ Demo pipeline complete")
    print(f"✓ Onboarding pipeline complete")
    print(f"✓ Changelog written")
    print(f"\nOutputs written to: outputs/accounts/{v1_results['account_id']}/")
    print(f"  v1/: memo.json, agent_spec.json")
    print(f"  v2/: memo.json, agent_spec.json, changelog.md")
    
    return {
        'account_id': v1_results['account_id'],
        'v1': v1_results,
        'v2': v2_results
    }


def run_batch_pipeline(
    demo_calls_dir: Path,
    onboarding_calls_dir: Path,
    outputs_base: str = None
) -> list:
    """
    Process all accounts in the dataset sequentially.
    """
    print("=" * 60)
    print("BATCH PIPELINE - Processing All Accounts")
    print("=" * 60)
    
    accounts = get_all_accounts(demo_calls_dir, onboarding_calls_dir)
    
    if not accounts:
        print("\n⚠️  No accounts found to process.")
        return []
    
    print(f"\nFound {len(accounts)} account(s) to process:\n")
    for account_id, _, _ in accounts:
        print(f"  • {account_id}")
    
    print()
    
    results = []
    total = len(accounts)
    
    for i, (account_id, demo_path, onboarding_path) in enumerate(accounts, 1):
        print("\n" + "=" * 60)
        print(f"Processing account {i}/{total}: {account_id}")
        print("=" * 60)
        
        try:
            result = run_full_pipeline(
                str(demo_path),
                str(onboarding_path),
                account_id,
                outputs_base
            )
            results.append({
                'account_id': account_id,
                'status': 'success',
                'result': result
            })
            print(f"\n✅ {account_id} completed successfully")
        except Exception as e:
            print(f"\n❌ {account_id} failed: {str(e)}")
            results.append({
                'account_id': account_id,
                'status': 'failed',
                'error': str(e)
            })
    
    # Print summary
    print("\n" + "=" * 60)
    print("BATCH PROCESSING COMPLETE")
    print("=" * 60)
    
    successful = [r for r in results if r['status'] == 'success']
    failed = [r for r in results if r['status'] == 'failed']
    
    print(f"\nTotal accounts: {total}")
    print(f"✅ Successful: {len(successful)}")
    print(f"❌ Failed: {len(failed)}")
    
    if failed:
        print("\nFailed accounts:")
        for r in failed:
            print(f"  • {r['account_id']}: {r.get('error', 'Unknown error')}")
    
    if successful:
        print("\nProcessed accounts:")
        for r in successful:
            account_id = r['account_id']
            v1_path = r['result']['v1']['memo_path'].replace('/memo.json', '')
            v2_path = r['result']['v2']['memo_path'].replace('/memo.json', '')
            print(f"  • {account_id}")
            print(f"    v1: {v1_path}")
            print(f"    v2: {v2_path}")
    
    return results


def main():
    """Command line entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Clara Pipeline - Turn transcripts into Retell configs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process a single account
  python run_pipeline.py demo.txt onboarding.txt --account-id my_account

  # Process all accounts in dataset/
  python run_pipeline.py --batch

  # Process all accounts with custom directories
  python run_pipeline.py --batch --demo-dir ./demos --onboarding-dir ./onboarding
        """
    )
    
    # Positional arguments (for single account mode)
    parser.add_argument('demo_transcript', nargs='?', help='Path to demo transcript (single account mode)')
    parser.add_argument('onboarding_transcript', nargs='?', help='Path to onboarding transcript (single account mode)')
    
    # Optional arguments
    parser.add_argument('--account-id', help='Account ID (single account mode, auto-generated if not provided)')
    parser.add_argument('--output-dir', help='Where to save files (default: ../outputs/accounts)')
    
    # Batch mode arguments
    parser.add_argument('--batch', action='store_true', help='Process all accounts in dataset/')
    parser.add_argument('--demo-dir', default='dataset/demo_calls', help='Directory containing demo transcripts (default: dataset/demo_calls)')
    parser.add_argument('--onboarding-dir', default='dataset/onboarding_calls', help='Directory containing onboarding transcripts (default: dataset/onboarding_calls)')
    
    args = parser.parse_args()
    
    # Determine mode
    if args.batch:
        # Batch mode - scan directories
        demo_dir = Path(args.demo_dir)
        onboarding_dir = Path(args.onboarding_dir)
        run_batch_pipeline(demo_dir, onboarding_dir, args.output_dir)
    
    elif args.demo_transcript and args.onboarding_transcript:
        # Single account mode
        if not os.path.exists(args.demo_transcript):
            print(f"Error: Can't find demo transcript: {args.demo_transcript}")
            sys.exit(1)
        
        if not os.path.exists(args.onboarding_transcript):
            print(f"Error: Can't find onboarding transcript: {args.onboarding_transcript}")
            sys.exit(1)
        
        run_full_pipeline(
            args.demo_transcript,
            args.onboarding_transcript,
            args.account_id,
            args.output_dir
        )
        print("\n✅ Finished!")
    
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
