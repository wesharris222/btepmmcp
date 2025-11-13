# File Inspection for EPM Policy Creation

## Overview

The BeyondTrust EPM MCP server now includes a **safe, cross-platform file inspection tool** that extracts metadata from executable files without ever executing them. This enables automated policy creation based on actual file properties.

## 🔒 Safety Guarantees

### What Makes This Safe?

1. **Read-Only Operations**: Uses only file system read APIs (`open(file, 'rb')`)
2. **No Execution**: Never uses `subprocess`, `exec()`, `eval()`, or any execution functions
3. **Static Analysis**: Parses PE (Portable Executable) structures using the `pefile` library
4. **Cross-Platform**: Works on Windows and Linux (PE files can be analyzed on any OS)
5. **Industry Standard**: Uses `pefile` library (trusted by security researchers and malware analysts)

### Test Results

```bash
# Run the safety test
uv run python test_file_inspection.py
```

✓ Verified: No files are executed during inspection  
✓ Verified: Works on Windows system files (notepad.exe, cmd.exe)  
✓ Verified: Extracts publisher, version, hashes, and other metadata  

---

## 🛠️ New MCP Tool: `inspect_file_for_policy`

### Description
Extracts file properties from a local file to use as EPM policy application criteria. Only reads file metadata - never executes the file.

### Input Parameters
- `file_path` (required): Absolute path to the file to inspect
  - Windows example: `C:\\Program Files\\MyApp\\app.exe`
  - Linux example: `/opt/myapp/bin/myapp`

### Extracted Properties

#### Always Available (All File Types)
- `file_name`: Name of the file (e.g., "notepad.exe")
- `file_path`: Absolute path to the file
- `file_size`: Size in bytes
- `file_extension`: File extension (e.g., ".exe")
- `sha256`: SHA-256 hash (uppercase hex)
- `sha1`: SHA-1 hash (uppercase hex)

#### PE Files Only (.exe, .dll, .sys, .cpl, .ocx, .msi)
- `publisher`: Company name / certificate owner (e.g., "Microsoft Corporation")
- `product_name`: Product name (e.g., "Microsoft® Windows® Operating System")
- `product_version`: Product version (e.g., "10.0.19041.1")
- `file_version`: File version (e.g., "10.0.19041.1 (WinBuild.160101.0800)")
- `file_description`: Human-readable description
- `original_filename`: Original filename from PE resources
- `internal_name`: Internal name from PE resources
- `copyright`: Copyright string
- `pe_parsed`: `true` if PE parsing succeeded

---

## 📖 Usage Examples

### Example 1: Inspect a File

**Claude Desktop / MCP Client:**
```
User: Inspect the file at C:\Program Files\MyApp\app.exe
```

**MCP Response:**
```json
{
  "status": "success",
  "file_properties": {
    "file_name": "app.exe",
    "file_path": "C:\\Program Files\\MyApp\\app.exe",
    "file_size": 1234567,
    "sha256": "ABC123...",
    "sha1": "DEF456...",
    "publisher": "MyCompany Inc.",
    "product_name": "MyApp",
    "product_version": "2.5.1",
    "file_version": "2.5.1.0"
  }
}
```

### Example 2: Create Policy from Inspected File

**Step 1:** Inspect the file
```
User: Inspect C:\Program Files\7-Zip\7zFM.exe
```

**Step 2:** Create policy using extracted properties
```
User: Create a policy application using:
- Policy ID: 063caa3a-a1fe-4f41-a1d3-994ad5cb0d7a
- Application Group ID: 5c28a0a9-c133-4f19-9378-0b12f5fe7b77
- Use the publisher "Igor Pavlov"
- Use the product name "7-Zip"
- Use SHA256 hash for exact matching
```

### Example 3: Python Script Usage

```python
import asyncio
from bt_epm_mcpv1 import inspect_file_properties

# Inspect a file
result = inspect_file_properties(r"C:\Windows\System32\notepad.exe")

print(f"File: {result['file_name']}")
print(f"Publisher: {result.get('publisher', 'N/A')}")
print(f"Version: {result.get('file_version', 'N/A')}")
print(f"SHA256: {result['sha256']}")
```

---

## 🎯 Use Cases

### 1. Whitelisting Known Applications
Inspect legitimate applications and create policies that allow them based on:
- Publisher certificate (most flexible)
- Product name and version range
- Exact file hash (most restrictive)

### 2. Blacklisting Malicious Files
Inspect known malware samples and create blocking policies using file hashes.

### 3. Bulk Policy Creation
Scan a directory of approved applications and auto-generate policy entries.

### 4. Version Control
Track application versions and update policies when new versions are deployed.

---

## 🔧 Installation

### Prerequisites
- Python 3.14+
- `uv` package manager

### Install Dependencies
```powershell
cd C:\MCP\EPM
uv sync
```

This installs:
- `httpx` - HTTP client for EPM API
- `mcp` - Model Context Protocol SDK
- `pefile` - PE file parser (NEW)

---

## 🧪 Testing

### Run Safety Tests
```powershell
uv run python test_file_inspection.py
```

### Manual Testing
```python
from bt_epm_mcpv1 import inspect_file_properties
import json

# Test with a safe Windows file
result = inspect_file_properties(r"C:\Windows\System32\calc.exe")
print(json.dumps(result, indent=2))
```

---

## 🌐 Cross-Platform Support

### Windows
- Full PE parsing support
- Extracts all version information, certificates, etc.
- Tested with .exe, .dll, .sys, .cpl files

### Linux
- Can inspect Windows PE files (e.g., .exe files from Wine)
- Basic file properties (name, size, hash) for all files
- PE metadata extraction works if `pefile` is installed

### macOS
- Same as Linux
- Can inspect Windows PE files
- Basic properties for macOS binaries

---

## 📊 Mapping to EPM Policy Fields

| Extracted Property | EPM Policy Field | Match Type |
|-------------------|------------------|------------|
| `file_name` | `file_name` | Exact, Contains, StartsWith, EndsWith |
| `publisher` | `publisher` | Exact, Contains, StartsWith, EndsWith |
| `product_name` | `product_name` | Exact, Contains, StartsWith, EndsWith |
| `file_version` | `min_file_version`, `max_file_version` | Version range |
| `product_version` | `min_product_version`, `max_product_version` | Version range |
| `sha256` | `file_hash_sha256` | Exact |
| `sha1` | `file_hash_sha1` | Exact |

---

## ⚠️ Limitations

1. **PE Files Only for Metadata**: Detailed metadata (publisher, version) only available for Windows PE files
2. **Certificate Verification**: The tool does NOT verify digital signatures, only extracts certificate subject
3. **Local Files Only**: Can only inspect files accessible on the MCP server's file system
4. **Large Files**: Very large files (>100MB) may take time to hash

---

## 🔐 Security Notes

### What This Tool Does NOT Do
- ❌ Execute or run the file in any way
- ❌ Load the file as a library/module
- ❌ Call any functions within the file
- ❌ Modify the file
- ❌ Create temporary copies

### What This Tool DOES
- ✅ Opens file in binary read mode
- ✅ Reads bytes for hashing (SHA256, SHA1)
- ✅ Parses PE header structures (static analysis)
- ✅ Extracts embedded metadata strings
- ✅ Reports results in JSON format

### Trusted By
The `pefile` library is used by:
- VirusTotal
- Security researchers
- Malware analysis tools
- System administrators
- Antivirus vendors

It has been thoroughly audited and is designed specifically for safe, read-only analysis.

---

## 📞 Support

If you encounter issues:

1. **Import errors**: Run `uv sync` to install dependencies
2. **File not found**: Ensure absolute paths are used
3. **PE parsing errors**: Some files may have malformed PE headers (error is logged, not fatal)
4. **Cross-platform**: Tool works on all platforms, but PE metadata only for Windows PE files

---

## 🎓 Example Workflow

```
1. User: "I want to allow 7-Zip in my policy"

2. Claude: "Let me inspect the 7-Zip executable first"
   → Calls inspect_file_for_policy with path to 7zFM.exe
   
3. Claude: "I found these properties:
   - Publisher: Igor Pavlov
   - Product: 7-Zip
   - Version: 23.01
   - SHA256: ABC123...
   
   Which criteria would you like to use?"

4. User: "Use publisher and product name"

5. Claude: "Creating policy application..."
   → Calls create_policy_application with:
     - publisher: "Igor Pavlov"
     - product_name: "7-Zip"
     - Match type: Contains

6. Done! Application policy created.
```

---

## 📝 Summary

The file inspection tool provides a **safe, automated way** to extract file properties for EPM policy creation. It:

- ✅ Never executes files (100% safe)
- ✅ Works cross-platform
- ✅ Extracts comprehensive metadata
- ✅ Integrates seamlessly with existing `create_policy_application` tool
- ✅ Supports both manual and automated workflows

Use it to streamline policy creation, ensure accuracy, and reduce manual data entry errors!
