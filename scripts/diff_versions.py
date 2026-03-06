"""
diff_versions.py

Compares v1 and v2 versions of account memos and agent specs.
Shows what changed between demo and onboarding.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple


def load_json(path: str) -> Dict[str, Any]:
    """Load a JSON file."""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def compare_values(v1_val: Any, v2_val: Any) -> str:
    """Compare two values and return a status string."""
    if v1_val == v2_val:
        return "unchanged"
    if v1_val is None or v1_val == "":
        return "added"
    if v2_val is None or v2_val == "":
        return "removed"
    return "changed"


def diff_memos(v1_memo: Dict, v2_memo: Dict) -> List[Dict]:
    """Compare two memo versions and return differences."""
    differences = []
    
    all_keys = set(v1_memo.keys()) | set(v2_memo.keys())
    
    for key in sorted(all_keys):
        v1_val = v1_memo.get(key)
        v2_val = v2_memo.get(key)
        
        status = compare_values(v1_val, v2_val)
        
        if status != "unchanged":
            differences.append({
                'field': key,
                'status': status,
                'v1_value': v1_val,
                'v2_value': v2_val
            })
    
    return differences


def print_diff(differences: List[Dict], account_id: str):
    """Print differences in a readable format."""
    print("=" * 60)
    print(f"Version Diff for: {account_id}")
    print("=" * 60)
    
    if not differences:
        print("\nNo changes found between v1 and v2.")
        return
    
    print(f"\n{len(differences)} field(s) changed:\n")
    
    for diff in differences:
        field = diff['field']
        status = diff['status']
        
        if status == "added":
            print(f"  + {field}: {diff['v2_value']}")
        elif status == "removed":
            print(f"  - {field}: {diff['v1_value']}")
        else:  # changed
            print(f"  ~ {field}:")
            print(f"      v1: {diff['v1_value']}")
            print(f"      v2: {diff['v2_value']}")
    
    print()


def diff_account(account_id: str, outputs_base: str = None):
    """Compare v1 and v2 for a specific account."""
    if outputs_base is None:
        outputs_base = Path(__file__).parent.parent / "outputs" / "accounts"
    else:
        outputs_base = Path(outputs_base)
    
    account_dir = outputs_base / account_id
    v1_path = account_dir / "v1" / "memo.json"
    v2_path = account_dir / "v2" / "memo.json"
    
    if not v1_path.exists():
        print(f"Error: v1 memo not found at {v1_path}")
        return None
    
    if not v2_path.exists():
        print(f"Error: v2 memo not found at {v2_path}")
        return None
    
    v1_memo = load_json(str(v1_path))
    v2_memo = load_json(str(v2_path))
    
    differences = diff_memos(v1_memo, v2_memo)
    print_diff(differences, account_id)
    
    return differences


def list_accounts(outputs_base: str = None) -> List[str]:
    """List all accounts in the outputs directory."""
    if outputs_base is None:
        outputs_base = Path(__file__).parent.parent / "outputs" / "accounts"
    else:
        outputs_base = Path(outputs_base)
    
    if not outputs_base.exists():
        return []
    
    accounts = []
    for item in outputs_base.iterdir():
        if item.is_dir() and (item / "v1" / "memo.json").exists():
            accounts.append(item.name)
    
    return sorted(accounts)


def main():
    """Command line entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Compare v1 and v2 versions of account data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compare specific account
  python diff_versions.py bens_electric

  # List all accounts with v1/v2 data
  python diff_versions.py --list

  # Compare all accounts
  python diff_versions.py --all
        """
    )
    
    parser.add_argument('account_id', nargs='?', help='Account ID to compare')
    parser.add_argument('--list', action='store_true', help='List all accounts')
    parser.add_argument('--all', action='store_true', help='Compare all accounts')
    parser.add_argument('--output-dir', default='outputs/accounts', help='Base output directory')
    
    args = parser.parse_args()
    
    if args.list:
        accounts = list_accounts(args.output_dir)
        if accounts:
            print("Accounts with v1/v2 data:")
            for acc in accounts:
                print(f"  • {acc}")
        else:
            print("No accounts found with v1/v2 data.")
    
    elif args.all:
        accounts = list_accounts(args.output_dir)
        if not accounts:
            print("No accounts found with v1/v2 data.")
            return
        
        print(f"Comparing {len(accounts)} account(s)...\n")
        
        for account_id in accounts:
            diff_account(account_id, args.output_dir)
    
    elif args.account_id:
        diff_account(args.account_id, args.output_dir)
    
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
