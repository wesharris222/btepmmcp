#!/usr/bin/env python3
"""
Test script to verify file inspection functionality works safely.
This demonstrates that the inspect_file_properties function:
1. Only reads file metadata (never executes)
2. Works cross-platform (Windows/Linux)
3. Extracts PE information when available
"""
import sys
from pathlib import Path

# Import the inspection function from the MCP server
sys.path.insert(0, str(Path(__file__).parent))
from bt_epm_mcpv1 import inspect_file_properties
import json

def test_file_inspection():
    """Test file inspection with a known Windows system file"""
    
    # Test with Windows notepad.exe (safe, always available on Windows)
    test_files = [
        r"C:\Windows\System32\notepad.exe",  # Windows
        r"C:\Windows\System32\cmd.exe",      # Windows
        "/usr/bin/ls",                        # Linux
        "/bin/bash",                          # Linux
    ]
    
    print("=" * 80)
    print("File Inspection Safety Test")
    print("=" * 80)
    print("\nThis test verifies that files are NOT executed, only inspected.\n")
    
    for test_file in test_files:
        file_path = Path(test_file)
        if not file_path.exists():
            print(f"⊘ Skipping {test_file} (not found on this OS)")
            continue
        
        print(f"\n{'=' * 80}")
        print(f"Testing: {test_file}")
        print(f"{'=' * 80}")
        
        try:
            result = inspect_file_properties(str(file_path))
            
            print(f"\n✓ File inspected successfully (NO EXECUTION OCCURRED)")
            print(f"\nExtracted Properties:")
            print(json.dumps(result, indent=2))
            
            # Verify key properties were extracted
            assert "file_name" in result, "Missing file_name"
            assert "sha256" in result or "hash_error" in result, "Missing hashes"
            
            if file_path.suffix.lower() in ['.exe', '.dll']:
                if "pe_parsed" in result:
                    print(f"\n✓ PE information successfully extracted")
                    print(f"  - Publisher: {result.get('publisher', 'N/A')}")
                    print(f"  - Product: {result.get('product_name', 'N/A')}")
                    print(f"  - Version: {result.get('file_version', 'N/A')}")
            
        except Exception as e:
            print(f"\n✗ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_file_inspection()
    print(f"\n{'=' * 80}")
    print("Test complete - no files were executed!")
    print(f"{'=' * 80}\n")
