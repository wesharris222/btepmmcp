# Sharing Guide: How to Share This MCP Server

This guide explains what users need to do to install and use your BeyondTrust EPM MCP server from GitHub.

---

## 📦 What You're Sharing

When you publish this to `github.com/wesharris222/btepmmcp`, users will get:

1. **MCP Server** (`bt_epm_mcpv1.py`) - Main application
2. **Dependencies** (`pyproject.toml`) - Required packages
3. **Documentation** - Complete setup and usage guides
4. **Tests** - Safety verification scripts
5. **Examples** - Configuration templates

---

## 👥 What Users Need

### Required

1. **BeyondTrust EPM Instance** with API access
2. **API Credentials** (Client ID + Secret)
3. **Python 3.14+** on their computer
4. **uv** package manager
5. **Claude Desktop** (or another MCP client)

### Optional

- Git (to clone the repo easily)
- Text editor (for configuration)

---

## 🚀 User Installation Steps (Quick Version)

### 1. Clone Repository

```bash
git clone https://github.com/wesharris222/btepmmcp.git
cd btepmmcp
```

### 2. Install Dependencies

```bash
uv sync
```

### 3. Configure Claude Desktop

Edit the config file and add:

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

**Linux:** `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "beyondtrust-epm": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/btepmmcp",
        "run",
        "bt_epm_mcpv1.py"
      ],
      "env": {
        "BT_EPM_BASE_URL": "https://their-subdomain-services.pm.beyondtrustcloud.com",
        "BT_EPM_CLIENT_ID": "their-client-id",
        "BT_EPM_CLIENT_SECRET": "their-client-secret"
      }
    }
  }
}
```

### 4. Restart Claude Desktop

Close and reopen Claude Desktop.

### 5. Test

In Claude:
```
List all EPM policies
```

---

## 📚 Documentation Files for Users

| File | Purpose |
|------|---------|
| `README.md` | Main documentation with features, usage examples |
| `INSTALLATION.md` | Detailed OS-specific installation steps |
| `QUICK_START.md` | Quick reference for common tasks |
| `FILE_INSPECTION_README.md` | File inspection feature details |
| `CONTRIBUTING.md` | For contributors |
| `claude_desktop_config.json.example` | Template config file |

---

## 🔒 Security Best Practices for Users

### What Users Must Do

1. **Never commit credentials**: The `.gitignore` file protects them
2. **Use secure credentials**: Get API keys from EPM console
3. **Protect config file**: Contains sensitive API credentials
4. **Review permissions**: Ensure API client has minimal required permissions

### What's Safe

- ✅ The code never logs credentials
- ✅ File inspection never executes files
- ✅ All API calls use HTTPS
- ✅ Credentials stored locally only (in Claude config)

---

## 🎯 Common User Questions

### "Where do I get API credentials?"

**Answer:** In your BeyondTrust EPM console:
1. Go to **Configuration** → **API Registration**
2. Create a new API client
3. Copy the Client ID and Client Secret

### "What permissions does the API client need?"

**Answer:** The API client needs:
- Read access to policies, computers, groups, users
- Write access to policies (for creating applications)
- Admin access request permissions (if using those features)

Recommend creating a dedicated API client with minimal required permissions.

### "Does this work on Mac/Linux?"

**Answer:** Yes! The MCP server is cross-platform:
- ✅ Windows - Full support
- ✅ macOS - Full support
- ✅ Linux - Full support

File inspection works on all platforms, even for Windows .exe files.

### "Is it safe to inspect malware?"

**Answer:** YES! The file inspection:
- Only reads file bytes (for hashing)
- Only parses PE headers (static analysis)
- Never executes the file
- Uses industry-standard `pefile` library

It's the same approach used by antivirus and security tools.

### "Can I use this without Claude Desktop?"

**Answer:** Yes, if you have another MCP-compatible client. The server follows the standard MCP protocol, so it works with any MCP client.

### "Do I need to keep updating it?"

**Answer:** Check for updates periodically:
```bash
cd btepmmcp
git pull origin main
uv sync  # Update dependencies if needed
```

Then restart Claude Desktop.

---

## 📋 Pre-Publication Checklist

Before pushing to GitHub, ensure:

- [ ] Remove real credentials from all files
- [ ] Test installation on fresh system
- [ ] Verify `.gitignore` is present
- [ ] All documentation is complete
- [ ] Example config file has placeholders
- [ ] README.md has correct GitHub URL
- [ ] License file is present (if needed)
- [ ] No sensitive data in commit history

---

## 🌐 Supporting Users

### GitHub Repository Structure

```
btepmmcp/
├── .gitignore                       # Protects sensitive files
├── README.md                        # Main entry point
├── INSTALLATION.md                  # Step-by-step install
├── QUICK_START.md                   # Quick reference
├── FILE_INSPECTION_README.md        # File inspection guide
├── CONTRIBUTING.md                  # Contribution guidelines
├── SHARING_GUIDE.md                 # This file
├── bt_epm_mcpv1.py                 # Main MCP server
├── pyproject.toml                   # Dependencies
├── test_file_inspection.py         # Safety tests
├── claude_desktop_config.json.example  # Config template
└── mcp_output/                      # Created at runtime
```

### GitHub Issues

Enable issues for:
- Bug reports
- Feature requests
- Installation help
- Questions

### GitHub Discussions

Enable discussions for:
- General questions
- Show and tell (how users are using it)
- Ideas and feedback

---

## 📱 User Communication

### Installation Announcement

When sharing, say:

> **BeyondTrust EPM MCP Server** is now available!
> 
> Automate your EPM management through Claude Desktop:
> - 🔐 Manage policies and applications
> - 🔍 Safely inspect files for policy creation  
> - 📊 Monitor computers, users, and access requests
> - ✅ 100% safe file inspection (never executes files)
> 
> **Get started:** https://github.com/wesharris222/btepmmcp
> 
> **Requirements:**
> - BeyondTrust EPM instance with API access
> - Python 3.14+
> - Claude Desktop
> 
> Full documentation and examples included!

### Quick Setup Instructions

For users who want the absolute minimum:

```bash
# 1. Clone
git clone https://github.com/wesharris222/btepmmcp.git
cd btepmmcp

# 2. Install
uv sync

# 3. Configure Claude Desktop (see README.md)

# 4. Restart Claude Desktop

# 5. Test: "List all EPM policies"
```

---

## 🔧 Troubleshooting Resources

Point users to:

1. **README.md** - General documentation
2. **INSTALLATION.md** - OS-specific setup issues
3. **GitHub Issues** - Known problems and solutions
4. **Claude Desktop logs** - For debugging MCP loading issues

### Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| "Missing environment variables" | Check `claude_desktop_config.json` has all 3 env vars |
| "Import pefile could not be resolved" | Run `uv sync` in the btepmmcp directory |
| "File not found" when inspecting | Use absolute paths (e.g., `C:\...` or `/usr/...`) |
| "HTTP 401 Unauthorized" | Verify API credentials are correct |
| MCP server not loading | Check logs in Claude Desktop logs folder |

---

## 🎓 Training Users

### Workshop Outline

1. **Introduction** (5 min)
   - What is MCP?
   - What can this server do?

2. **Installation** (10 min)
   - Live demo of setup
   - Common pitfalls

3. **Basic Usage** (15 min)
   - List policies
   - Inspect files
   - Create policy applications

4. **Advanced Features** (10 min)
   - Automation workflows
   - Batch operations
   - Integration patterns

5. **Q&A** (10 min)

### Video Tutorial Script

1. Show the GitHub repo
2. Clone and install dependencies
3. Get API credentials from EPM
4. Configure Claude Desktop
5. Restart and test
6. Demo key features:
   - Policy listing
   - File inspection
   - Policy creation

---

## 📊 Success Metrics

Track (if possible):
- GitHub stars/forks
- Issue resolution time
- User feedback
- Feature requests
- Contribution rate

---

## 🎉 You're Ready!

Users now have everything they need:

✅ Complete installation instructions  
✅ Cross-platform support  
✅ Safety documentation  
✅ Usage examples  
✅ Troubleshooting guides  
✅ Contribution guidelines  

**Next Steps:**

1. Push to GitHub: `git push origin main`
2. Create a release (optional)
3. Share with your community!
4. Monitor issues and feedback
5. Update documentation as needed

---

**Happy sharing!** 🚀
