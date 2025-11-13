# Quick Start: File Inspection for EPM Policies

## Installation (One-Time Setup)

```powershell
cd C:\MCP\EPM
uv sync
```

✅ This installs the `pefile` library needed for PE file analysis.

---

## Usage Examples

### Example 1: Simple File Inspection

**User:** "Inspect the file at C:\Windows\System32\notepad.exe"

**Response:**
```json
{
  "file_name": "notepad.exe",
  "sha256": "1552F6A579B77B61460DF56CB4B2CE0A34FE96B6176829D7916275B806EDC2BB",
  "publisher": "Microsoft Corporation",
  "product_name": "Microsoft® Windows® Operating System",
  "file_version": "10.0.26100.5074"
}
```

### Example 2: Create Policy from File

**Step 1:** Inspect
```
User: "Inspect C:\Program Files\7-Zip\7zFM.exe"
```

**Step 2:** Review properties returned

**Step 3:** Create policy
```
User: "Create a policy application in policy <policy-id>, 
      group <group-id>, using the publisher 'Igor Pavlov' 
      and product name '7-Zip' from the inspected file"
```

### Example 3: Hash-Based Policy

**User:** "Inspect myapp.exe and create a policy using its SHA256 hash"

The tool will:
1. Extract the SHA256 hash
2. Create a policy entry that only allows that exact file version

---

## Safety Notes

✅ **Files are NEVER executed**  
✅ **Only metadata is read**  
✅ **Works cross-platform**  
✅ **Uses industry-standard `pefile` library**  

---

## Supported File Types

### Full Metadata Extraction
- `.exe` - Windows executables
- `.dll` - Dynamic link libraries
- `.sys` - System drivers
- `.cpl` - Control panel applets
- `.ocx` - ActiveX controls
- `.msi` - Windows installers

### Basic Properties (All Files)
- File name, size, path
- SHA256 and SHA1 hashes

---

## Common Use Cases

### 1. Whitelist Known Application
```
1. Inspect the application executable
2. Use publisher + product name for flexibility
3. Allows future versions from same publisher
```

### 2. Exact Version Control
```
1. Inspect the application
2. Use SHA256 hash for exact matching
3. Only allows this specific version
```

### 3. Block Malware
```
1. Inspect suspicious file
2. Extract SHA256 hash
3. Add to blacklist policy group
```

---

## Property → Policy Field Mapping

| Extracted | Use in Policy As |
|-----------|------------------|
| `file_name` | `file_name` (flexible matching) |
| `publisher` | `publisher` (recommended) |
| `product_name` | `product_name` |
| `file_version` | `min_file_version` / `max_file_version` |
| `sha256` | `file_hash_sha256` (exact match) |
| `sha1` | `file_hash_sha1` (exact match) |

---

## Testing

```powershell
# Quick test
uv run python test_file_inspection.py

# Manual test
uv run python -c "from bt_epm_mcpv1 import inspect_file_properties; import json; print(json.dumps(inspect_file_properties('C:\\Windows\\System32\\calc.exe'), indent=2))"
```

---

## Troubleshooting

**Problem:** "Import pefile could not be resolved"  
**Solution:** Run `uv sync` in the project directory

**Problem:** "File not found"  
**Solution:** Use absolute paths (C:\...\file.exe or /usr/bin/file)

**Problem:** "PE parsing error"  
**Solution:** Normal - file may not be a valid PE file. Basic properties still extracted.

---

## 🎉 That's It!

You now have a safe, automated way to inspect files and create EPM policies based on their properties!

For more details, see:
- `FILE_INSPECTION_README.md` - Complete documentation
- `IMPLEMENTATION_SUMMARY.md` - Technical details
- `test_file_inspection.py` - Working examples
