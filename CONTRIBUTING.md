# Contributing to BeyondTrust EPM MCP Server

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR-USERNAME/btepmmcp.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes
6. Submit a pull request

## Development Setup

```bash
# Clone the repo
git clone https://github.com/wesharris222/btepmmcp.git
cd btepmmcp

# Install dependencies
uv sync

# Create test config (DO NOT commit this file)
cp claude_desktop_config.json.example claude_desktop_config.json
# Edit with your test credentials
```

## Code Style

- Follow PEP 8 style guidelines
- Use type hints where possible
- Add docstrings to functions and classes
- Keep functions focused and under 50 lines when possible

### Example Function

```python
def extract_file_metadata(file_path: str) -> dict:
    """
    Extract metadata from a file safely.
    
    Args:
        file_path: Absolute path to the file
        
    Returns:
        Dictionary containing file metadata
        
    Raises:
        ValueError: If file does not exist
    """
    # Implementation
    pass
```

## Testing

### Run Safety Tests

```bash
uv run python test_file_inspection.py
```

### Test New Features

1. Add tests for new functionality
2. Ensure existing tests still pass
3. Test cross-platform compatibility (Windows/Linux/macOS)

### Manual Testing

Test with Claude Desktop:
1. Update your local config with test credentials
2. Restart Claude Desktop
3. Verify new features work as expected

## Adding New Tools

When adding a new MCP tool:

1. **Add to `list_tools()`**
   ```python
   Tool(
       name="new_tool_name",
       description="Clear description of what it does",
       inputSchema={
           "type": "object",
           "properties": {
               "param": {"type": "string", "description": "Parameter description"}
           },
           "required": ["param"]
       }
   )
   ```

2. **Add handler in `call_tool()`**
   ```python
   elif name == "new_tool_name":
       param = arguments["param"]
       result = await client.get(f"/api/endpoint/{param}")
       file_path = save_query_results(name, arguments, result)
       return [TextContent(type="text", text=json.dumps({
           "status": "success",
           "saved_to": file_path,
           "result": result
       }, indent=2))]
   ```

3. **Document in README.md** under "Available Tools"

4. **Add usage examples** in README.md

## Safety Guidelines

### File Operations

When working with file operations:

- ✅ **DO**: Use read-only operations
- ✅ **DO**: Validate file paths
- ✅ **DO**: Handle errors gracefully
- ❌ **DON'T**: Execute files
- ❌ **DON'T**: Use `subprocess` for file inspection
- ❌ **DON'T**: Use `eval()` or `exec()`

### API Operations

- Always use the BeyondTrust client methods
- Include proper error handling
- Save results using `save_query_results()`
- Never log sensitive data (credentials, tokens)

## Documentation

Update documentation when:
- Adding new features
- Changing existing functionality
- Fixing bugs that affect usage

Documentation files:
- `README.md` - Main documentation
- `INSTALLATION.md` - Installation instructions
- `FILE_INSPECTION_README.md` - File inspection details
- `QUICK_START.md` - Quick reference
- Code comments and docstrings

## Pull Request Process

1. **Create a clear PR description**
   - What does this change?
   - Why is this change needed?
   - How was it tested?

2. **Ensure tests pass**
   - Run existing tests
   - Add new tests for new features

3. **Update documentation**
   - Update relevant .md files
   - Add docstrings and comments

4. **Keep PRs focused**
   - One feature/fix per PR
   - Break large changes into smaller PRs

5. **Respond to feedback**
   - Address review comments
   - Make requested changes

## Commit Messages

Use clear, descriptive commit messages:

```
feat: Add batch file inspection tool
fix: Correct endpoint path for create_policy_application
docs: Update installation instructions for Linux
test: Add tests for file hash calculation
refactor: Simplify error handling in API client
```

Prefixes:
- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation only
- `test:` - Adding or updating tests
- `refactor:` - Code refactoring
- `chore:` - Maintenance tasks

## Issues

When opening an issue:

### Bug Reports

Include:
- Description of the bug
- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment (OS, Python version, etc.)
- Error messages and logs

### Feature Requests

Include:
- Description of the feature
- Use case / why it's needed
- Proposed implementation (if any)
- Examples of usage

## Security

If you discover a security vulnerability:

1. **DO NOT** open a public issue
2. Email the maintainer directly
3. Include details of the vulnerability
4. Wait for acknowledgment before disclosure

## Questions?

- Open a discussion on GitHub
- Check existing issues
- Review the documentation

## Code of Conduct

- Be respectful and inclusive
- Welcome newcomers
- Focus on constructive feedback
- Help others learn

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

---

Thank you for contributing! 🎉
