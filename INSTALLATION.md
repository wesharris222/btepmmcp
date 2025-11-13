# Installation Guide for BeyondTrust EPM MCP Server

Complete step-by-step installation instructions for different operating systems.

---

## Table of Contents

- [Windows Installation](#windows-installation)
- [macOS Installation](#macos-installation)
- [Linux Installation](#linux-installation)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

---

## Windows Installation

### Step 1: Install Prerequisites

#### 1.1 Install Python 3.14+

Download from [python.org](https://www.python.org/downloads/) or use winget:

```powershell
winget install Python.Python.3.14
```

Verify installation:
```powershell
python --version
```

#### 1.2 Install uv Package Manager

```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Or using pip:
```powershell
pip install uv
```

Verify installation:
```powershell
uv --version
```

#### 1.3 Install Claude Desktop

Download from [claude.ai/download](https://claude.ai/download)

### Step 2: Clone Repository

```powershell
# Navigate to your desired location
cd C:\Users\YourUsername\Documents

# Clone the repository
git clone https://github.com/wesharris222/btepmmcp.git
cd btepmmcp
```

Or download as ZIP:
1. Go to https://github.com/wesharris222/btepmmcp
2. Click "Code" → "Download ZIP"
3. Extract to `C:\Users\YourUsername\Documents\btepmmcp`

### Step 3: Install Dependencies

```powershell
cd C:\Users\YourUsername\Documents\btepmmcp
uv sync
```

Expected output:
```
Resolved 34 packages in 268ms
Installed 3 packages in 100ms
 + httpx==0.28.1
 + mcp==1.21.0
 + pefile==2024.8.26
```

### Step 4: Get EPM API Credentials

1. Log into your BeyondTrust EPM console
2. Navigate to **Configuration** → **API Registration**
3. Click **Create API Client**
4. Copy these values:
   - **Base URL**: `https://[subdomain]-services.pm.beyondtrustcloud.com`
   - **Client ID**: (GUID format)
   - **Client Secret**: (base64 string)

### Step 5: Configure Claude Desktop

#### 5.1 Locate Config File

```powershell
notepad "%APPDATA%\Claude\claude_desktop_config.json"
```

#### 5.2 Add Configuration

If the file doesn't exist, create it. Add this JSON:

```json
{
  "mcpServers": {
    "beyondtrust-epm": {
      "command": "uv",
      "args": [
        "--directory",
        "C:/Users/YourUsername/Documents/btepmmcp",
        "run",
        "bt_epm_mcpv1.py"
      ],
      "env": {
        "BT_EPM_BASE_URL": "https://your-subdomain-services.pm.beyondtrustcloud.com",
        "BT_EPM_CLIENT_ID": "your-client-id-here",
        "BT_EPM_CLIENT_SECRET": "your-client-secret-here"
      }
    }
  }
}
```

**Replace:**
- `C:/Users/YourUsername/Documents/btepmmcp` → Your actual path (use forward slashes)
- `your-subdomain` → Your EPM subdomain
- `your-client-id-here` → Your API client ID
- `your-client-secret-here` → Your API client secret

**Important:** Use forward slashes (`/`) not backslashes (`\`) in the directory path!

#### 5.3 Verify JSON Syntax

Use a JSON validator or:
```powershell
python -m json.tool "%APPDATA%\Claude\claude_desktop_config.json"
```

### Step 6: Restart Claude Desktop

1. Close Claude Desktop completely
2. Reopen Claude Desktop
3. Wait for MCP server to load (check system tray icon)

### Step 7: Test Installation

In Claude Desktop:
```
List all EPM policies
```

Success! You should see your EPM policies.

---

## macOS Installation

### Step 1: Install Prerequisites

#### 1.1 Install Homebrew (if not installed)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

#### 1.2 Install Python 3.14+

```bash
brew install python@3.14
```

Verify:
```bash
python3 --version
```

#### 1.3 Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Or using pip:
```bash
pip3 install uv
```

Verify:
```bash
uv --version
```

#### 1.4 Install Claude Desktop

Download from [claude.ai/download](https://claude.ai/download)

### Step 2: Clone Repository

```bash
cd ~/Documents
git clone https://github.com/wesharris222/btepmmcp.git
cd btepmmcp
```

### Step 3: Install Dependencies

```bash
uv sync
```

### Step 4: Get EPM API Credentials

(Same as Windows - see Step 4 above)

### Step 5: Configure Claude Desktop

#### 5.1 Edit Config File

```bash
nano ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

Or use your preferred editor:
```bash
open -a TextEdit ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

#### 5.2 Add Configuration

```json
{
  "mcpServers": {
    "beyondtrust-epm": {
      "command": "uv",
      "args": [
        "--directory",
        "/Users/YourUsername/Documents/btepmmcp",
        "run",
        "bt_epm_mcpv1.py"
      ],
      "env": {
        "BT_EPM_BASE_URL": "https://your-subdomain-services.pm.beyondtrustcloud.com",
        "BT_EPM_CLIENT_ID": "your-client-id-here",
        "BT_EPM_CLIENT_SECRET": "your-client-secret-here"
      }
    }
  }
}
```

**Replace** the placeholders with your actual values.

#### 5.3 Verify JSON

```bash
python3 -m json.tool ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

### Step 6: Restart Claude Desktop

Quit and reopen Claude Desktop.

### Step 7: Test Installation

In Claude:
```
List all EPM policies
```

---

## Linux Installation

### Step 1: Install Prerequisites

#### Ubuntu/Debian

```bash
# Update package list
sudo apt update

# Install Python 3.14+
sudo apt install python3.14 python3.14-venv python3-pip

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install Claude Desktop (if available)
# Or use Claude in browser with MCP support
```

#### Fedora/RHEL

```bash
# Install Python
sudo dnf install python3.14 python3-pip

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### Arch Linux

```bash
# Install Python
sudo pacman -S python

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Step 2: Clone Repository

```bash
cd ~/Documents
git clone https://github.com/wesharris222/btepmmcp.git
cd btepmmcp
```

### Step 3: Install Dependencies

```bash
uv sync
```

### Step 4: Configure MCP Client

#### For Claude Desktop (if available)

```bash
mkdir -p ~/.config/Claude
nano ~/.config/Claude/claude_desktop_config.json
```

Add configuration:
```json
{
  "mcpServers": {
    "beyondtrust-epm": {
      "command": "uv",
      "args": [
        "--directory",
        "/home/yourusername/Documents/btepmmcp",
        "run",
        "bt_epm_mcpv1.py"
      ],
      "env": {
        "BT_EPM_BASE_URL": "https://your-subdomain-services.pm.beyondtrustcloud.com",
        "BT_EPM_CLIENT_ID": "your-client-id-here",
        "BT_EPM_CLIENT_SECRET": "your-client-secret-here"
      }
    }
  }
}
```

#### For Other MCP Clients

Refer to your MCP client's documentation for configuration format.

### Step 5: Test Installation

Restart your MCP client and test:
```
List all EPM policies
```

---

## Verification

### Check MCP Server Status

The MCP server should start automatically when Claude Desktop launches.

### Manual Test

Run the server manually to check for errors:

**Windows:**
```powershell
cd C:\Users\YourUsername\Documents\btepmmcp
uv run bt_epm_mcpv1.py
```

**macOS/Linux:**
```bash
cd ~/Documents/btepmmcp
uv run bt_epm_mcpv1.py
```

Expected output:
```
Starting BeyondTrust EPM MCP Server...

Initialized EPM client for https://your-subdomain-services.pm.beyondtrustcloud.com
```

Press `Ctrl+C` to stop.

### Test File Inspection

**Windows:**
```powershell
uv run python test_file_inspection.py
```

**macOS/Linux:**
```bash
uv run python test_file_inspection.py
```

Should output:
```
✓ File inspected successfully (NO EXECUTION OCCURRED)
```

---

## Troubleshooting

### Python Not Found

**Windows:**
```powershell
# Add Python to PATH
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\Users\YourUsername\AppData\Local\Programs\Python\Python314", "User")
```

**macOS/Linux:**
```bash
# Add to ~/.bashrc or ~/.zshrc
export PATH="/usr/local/bin/python3.14:$PATH"
```

### uv Command Not Found

**All Platforms:**
```bash
# Reload shell configuration
source ~/.bashrc   # or ~/.zshrc for zsh
```

Or install via pip:
```bash
pip install uv
# or
pip3 install uv
```

### Permission Denied (Linux/macOS)

```bash
# Make script executable
chmod +x ~/Documents/btepmmcp/bt_epm_mcpv1.py

# Or run with python explicitly
uv run python bt_epm_mcpv1.py
```

### Config File Issues

**Validate JSON syntax:**
```bash
# Python built-in validator
python -m json.tool /path/to/claude_desktop_config.json

# Or use jq
jq . /path/to/claude_desktop_config.json
```

**Common mistakes:**
- Missing commas between sections
- Backslashes in paths (use forward slashes)
- Quotes not properly escaped
- Missing environment variables

### MCP Server Not Loading

**Check Claude Desktop logs:**

**Windows:**
```powershell
type "%APPDATA%\Claude\logs\mcp.log"
```

**macOS:**
```bash
cat ~/Library/Logs/Claude/mcp.log
```

**Linux:**
```bash
cat ~/.config/Claude/logs/mcp.log
```

### API Connection Issues

**Test credentials manually:**

```bash
curl -X POST "https://your-subdomain-services.pm.beyondtrustcloud.com/oauth/connect/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials&client_id=YOUR_ID&client_secret=YOUR_SECRET"
```

Should return:
```json
{
  "access_token": "...",
  "token_type": "Bearer",
  "expires_in": 3600
}
```

---

## Next Steps

After successful installation:

1. Read [QUICK_START.md](QUICK_START.md) for usage examples
2. Review [FILE_INSPECTION_README.md](FILE_INSPECTION_README.md) for file inspection details
3. Try creating your first policy!

---

## Need Help?

- Check the [main README](README.md) for more documentation
- Review the [Troubleshooting section](#troubleshooting)
- Open an issue on GitHub: https://github.com/wesharris222/btepmmcp/issues

---

**Happy automating!** 🎉
