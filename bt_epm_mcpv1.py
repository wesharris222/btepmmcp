#!/usr/bin/env python3
from typing import Any, Optional
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Resource, Tool, TextContent
import httpx
import asyncio
import os
import sys
import json
import hashlib
import signal
from datetime import datetime, timedelta
from pathlib import Path

# ----------------------------
# SIGNAL HANDLING & CLEANUP
# ----------------------------
shutdown_event = asyncio.Event()

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    print(f"\nReceived signal {signum}, shutting down...", file=sys.stderr)
    shutdown_event.set()

# Register signal handlers for graceful shutdown
signal.signal(signal.SIGINT, signal_handler)   # Ctrl+C
signal.signal(signal.SIGTERM, signal_handler)  # Termination signal
if sys.platform == "win32":
    # Windows-specific signals
    signal.signal(signal.SIGBREAK, signal_handler)  # Ctrl+Break

# ----------------------------
# FILE OUTPUT CONFIGURATION
# ----------------------------
OUTPUT_DIR = Path("C:/MCP/EPM/mcp_output")
OUTPUT_DIR.mkdir(exist_ok=True)

def save_query_results(query_name: str, arguments: dict, result: dict):
    """Save query results to JSON files"""
    timestamp = datetime.now().isoformat()
    output_data = {
        "timestamp": timestamp,
        "query_name": query_name,
        "arguments": arguments,
        "result": result
    }
    # Save as latest.json (always overwritten)
    latest_file = OUTPUT_DIR / "latest.json"
    with open(latest_file, "w") as f:
        json.dump(output_data, f, indent=2)
    # Save timestamped version (archived)
    safe_timestamp = timestamp.replace(":", "-").replace(".", "-")
    archived_file = OUTPUT_DIR / f"{query_name}_{safe_timestamp}.json"
    with open(archived_file, "w") as f:
        json.dump(output_data, f, indent=2)
    print(f"✓ Saved results to {latest_file} and {archived_file}", file=sys.stderr)
    return str(latest_file.absolute())

# ----------------------------
# FILE INSPECTION (SAFE - NO EXECUTION)
# ----------------------------
def inspect_file_properties(file_path: str) -> dict:
    """
    Extract file metadata for EPM policy matching.
    100% safe - only reads file properties, never executes code.
    Works cross-platform (Windows/Linux) with best-effort PE parsing.
    """
    path = Path(file_path)
    
    # Basic validation
    if not path.exists():
        raise ValueError(f"File not found: {file_path}")
    if not path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")
    
    # Temporary raw result for parsing
    raw_result = {
        "file_name": path.name,
        "file_path": str(path.absolute()),
        "file_size": path.stat().st_size,
        "file_extension": path.suffix.lower(),
    }
    
    # Calculate file hashes (safe - just reads bytes)
    try:
        with open(path, 'rb') as f:
            data = f.read()
            raw_result["sha256"] = hashlib.sha256(data).hexdigest().upper()
            raw_result["sha1"] = hashlib.sha1(data).hexdigest().upper()
    except Exception as e:
        raw_result["hash_error"] = f"Failed to calculate hashes: {str(e)}"
    
    # Extract PE metadata for Windows executables (works on any OS)
    pe_extensions = ['.exe', '.dll', '.sys', '.cpl', '.ocx', '.msi']
    if path.suffix.lower() in pe_extensions:
        try:
            import pefile
            pe = pefile.PE(str(path), fast_load=True)
            pe.parse_data_directories()
            
            # Extract version info from PE resources
            if hasattr(pe, 'VS_VERSIONINFO'):
                try:
                    for file_info in pe.FileInfo:
                        for entry in file_info:
                            if hasattr(entry, 'StringTable'):
                                for st in entry.StringTable:
                                    for key, value in st.entries.items():
                                        key_str = key.decode('utf-8', errors='ignore')
                                        value_str = value.decode('utf-8', errors='ignore')
                                        
                                        if key_str == 'ProductName':
                                            raw_result['raw_product_name'] = value_str
                                        elif key_str == 'ProductVersion':
                                            raw_result['raw_product_version'] = value_str
                                        elif key_str == 'FileVersion':
                                            raw_result['raw_file_version'] = value_str
                                        elif key_str == 'CompanyName':
                                            raw_result['raw_company_name'] = value_str
                                        elif key_str == 'FileDescription':
                                            raw_result['raw_file_description'] = value_str
                                        elif key_str == 'OriginalFilename':
                                            raw_result['raw_original_filename'] = value_str
                                        elif key_str == 'InternalName':
                                            raw_result['raw_internal_name'] = value_str
                                        elif key_str == 'LegalCopyright':
                                            raw_result['raw_copyright'] = value_str
                except Exception as e:
                    raw_result['version_info_error'] = f"Could not parse version info: {str(e)}"
            
            # Extract fixed file info (numeric versions)
            if hasattr(pe, 'VS_FIXEDFILEINFO'):
                try:
                    fixed_info = pe.VS_FIXEDFILEINFO[0]
                    file_ver = f"{fixed_info.FileVersionMS >> 16}.{fixed_info.FileVersionMS & 0xFFFF}.{fixed_info.FileVersionLS >> 16}.{fixed_info.FileVersionLS & 0xFFFF}"
                    prod_ver = f"{fixed_info.ProductVersionMS >> 16}.{fixed_info.ProductVersionMS & 0xFFFF}.{fixed_info.ProductVersionLS >> 16}.{fixed_info.ProductVersionLS & 0xFFFF}"
                    
                    if 'raw_file_version' not in raw_result:
                        raw_result['raw_file_version'] = file_ver
                    if 'raw_product_version' not in raw_result:
                        raw_result['raw_product_version'] = prod_ver
                except Exception as e:
                    raw_result['fixed_info_error'] = f"Could not parse fixed info: {str(e)}"
            
            pe.close()
            raw_result['pe_parsed'] = True
            
        except ImportError:
            raw_result['pe_parsing_error'] = "pefile library not installed - install with: pip install pefile"
        except Exception as e:
            raw_result['pe_parsing_error'] = f"Could not parse PE file: {str(e)}"
    
    # Now map to EPM application definition criteria
    epm_mapped = {}
    unused_metadata = {}
    
    # FileName - EPM criterion
    if "file_name" in raw_result:
        epm_mapped["FileName"] = {
            "value": raw_result["file_name"],
            "epm_field": "file_name",
            "compatible_match_types": ["Exact", "Contains", "StartsWith", "EndsWith"],
            "recommended_match_type": "Exact",
            "case_sensitive_supported": True
        }
    
    # Publisher - EPM criterion (maps to CompanyName)
    if "raw_company_name" in raw_result:
        epm_mapped["Publisher"] = {
            "value": raw_result["raw_company_name"],
            "epm_field": "publisher",
            "compatible_match_types": ["Exact", "Contains", "StartsWith", "EndsWith"],
            "recommended_match_type": "Contains",
            "case_sensitive_supported": True
        }
    
    # ProductName - EPM criterion
    if "raw_product_name" in raw_result:
        epm_mapped["ProductName"] = {
            "value": raw_result["raw_product_name"],
            "epm_field": "product_name",
            "compatible_match_types": ["Exact", "Contains", "StartsWith", "EndsWith"],
            "recommended_match_type": "Contains",
            "case_sensitive_supported": True
        }
    
    # FileHashSHA256 - EPM criterion
    if "sha256" in raw_result:
        epm_mapped["FileHashSHA256"] = {
            "value": raw_result["sha256"],
            "epm_field": "file_hash_sha256",
            "compatible_match_types": ["Exact"],
            "recommended_match_type": "Exact",
            "case_sensitive_supported": False,
            "note": "Hash matching is always exact"
        }
    
    # FileHashSHA1 - EPM criterion
    if "sha1" in raw_result:
        epm_mapped["FileHashSHA1"] = {
            "value": raw_result["sha1"],
            "epm_field": "file_hash_sha1",
            "compatible_match_types": ["Exact"],
            "recommended_match_type": "Exact",
            "case_sensitive_supported": False,
            "note": "Hash matching is always exact"
        }
    
    # MinFileVersion / MaxFileVersion - EPM criteria
    if "raw_file_version" in raw_result:
        epm_mapped["FileVersion"] = {
            "value": raw_result["raw_file_version"],
            "epm_field": "min_file_version / max_file_version",
            "compatible_match_types": ["Version Range"],
            "recommended_match_type": "Version Range",
            "note": "Use as min_file_version or max_file_version in create_policy_application"
        }
    
    # MinProductVersion / MaxProductVersion - EPM criteria
    if "raw_product_version" in raw_result:
        epm_mapped["ProductVersion"] = {
            "value": raw_result["raw_product_version"],
            "epm_field": "min_product_version / max_product_version",
            "compatible_match_types": ["Version Range"],
            "recommended_match_type": "Version Range",
            "note": "Use as min_product_version or max_product_version in create_policy_application"
        }
    
    # Unused metadata (informational only, not mappable to EPM criteria)
    if "raw_file_description" in raw_result:
        unused_metadata["FileDescription"] = {
            "value": raw_result["raw_file_description"],
            "reason": "Not directly mappable to EPM application definition criteria"
        }
    
    if "raw_original_filename" in raw_result:
        unused_metadata["OriginalFilename"] = {
            "value": raw_result["raw_original_filename"],
            "reason": "Not directly mappable - use FileName instead"
        }
    
    if "raw_internal_name" in raw_result:
        unused_metadata["InternalName"] = {
            "value": raw_result["raw_internal_name"],
            "reason": "Not directly mappable to EPM application definition criteria"
        }
    
    if "raw_copyright" in raw_result:
        unused_metadata["LegalCopyright"] = {
            "value": raw_result["raw_copyright"],
            "reason": "Not directly mappable to EPM application definition criteria"
        }
    
    if "file_path" in raw_result:
        unused_metadata["FilePath"] = {
            "value": raw_result["file_path"],
            "reason": "Informational only - EPM uses FileName, not full path"
        }
    
    if "file_size" in raw_result:
        unused_metadata["FileSize"] = {
            "value": raw_result["file_size"],
            "reason": "Not supported as EPM application definition criterion"
        }
    
    if "file_extension" in raw_result:
        unused_metadata["FileExtension"] = {
            "value": raw_result["file_extension"],
            "reason": "Use Type parameter in create_policy_application instead (e.g., 'exe', 'msi')"
        }
    
    # Include errors if any
    if "hash_error" in raw_result:
        unused_metadata["HashError"] = {
            "value": raw_result["hash_error"],
            "reason": "Error during hash calculation"
        }
    
    if "pe_parsing_error" in raw_result:
        unused_metadata["PEParsingError"] = {
            "value": raw_result["pe_parsing_error"],
            "reason": "Error during PE file parsing"
        }
    
    if "version_info_error" in raw_result:
        unused_metadata["VersionInfoError"] = {
            "value": raw_result["version_info_error"],
            "reason": "Error parsing version information"
        }
    
    if "fixed_info_error" in raw_result:
        unused_metadata["FixedInfoError"] = {
            "value": raw_result["fixed_info_error"],
            "reason": "Error parsing fixed file info"
        }
    
    # Build final structured result
    result = {
        "epm_application_criteria": epm_mapped,
        "unused_metadata": unused_metadata,
        "summary": {
            "inspected_file": raw_result.get("file_path", file_path),
            "usable_criteria_count": len(epm_mapped),
            "unused_metadata_count": len(unused_metadata),
            "pe_file_parsed": raw_result.get("pe_parsed", False)
        }
    }
    
    return result

# ----------------------------
# INITIALIZATION & CLIENT
# ----------------------------
print("Starting BeyondTrust EPM MCP Server...\n", file=sys.stderr)

class BeyondTrustEpmClient:
    def __init__(self, base_url: str, client_id: str, client_secret: str):
        # EPM API URL format: https://[subdomain]-services.pm.beyondtrustcloud.com
        self.base_url = base_url.rstrip("/")
        self.client_id = client_id
        self.client_secret = client_secret
        self.http_client = httpx.AsyncClient(timeout=30.0)
        self.access_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None
        self._closed = False
        print(f"Initialized EPM client for {self.base_url}", file=sys.stderr)
    
    async def _authenticate(self):
        if self._closed:
            raise RuntimeError("Client is closed")
        if self.access_token and self.token_expires_at and datetime.now() < self.token_expires_at - timedelta(minutes=5):
            return
        # EPM uses OAuth 2.0 client credentials flow
        token_url = f"{self.base_url}/oauth/connect/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        try:
            response = await self.http_client.post(token_url, data=data, headers=headers)
            response.raise_for_status()
            token_data = response.json()
            self.access_token = token_data["access_token"]
            self.token_expires_at = datetime.now() + timedelta(seconds=token_data["expires_in"])
            print(f"✓ Authenticated to EPM, token expires in {token_data['expires_in']}s", file=sys.stderr)
        except Exception as e:
            print(f"✗ EPM Auth failed: {e}", file=sys.stderr)
            raise
    
    async def _request(self, method, path, **kwargs):
        if self._closed:
            raise RuntimeError("Client is closed")
        await self._authenticate()
        # EPM Management API base path
        # PolicyEditor endpoints use /management-api/PolicyEditor/v3 (no /v1)
        # Other endpoints use /management-api/v1
        if path.startswith("/PolicyEditor/"):
            url = f"{self.base_url}/management-api{path}"
        else:
            url = f"{self.base_url}/management-api/v1{path}"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json"
        }
        if method in ["POST", "PUT", "PATCH"] and "json" in kwargs:
            headers["Content-Type"] = "application/json"
        print(f"{method} {url}", file=sys.stderr)
        try:
            response = await self.http_client.request(method, url, headers=headers, **kwargs)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"HTTP Error: {e.response.status_code} - {e.response.text}", file=sys.stderr)
            raise
    
    async def get(self, path, **kwargs):
        return await self._request("GET", path, **kwargs)
    
    async def post(self, path, **kwargs):
        return await self._request("POST", path, **kwargs)
    
    async def put(self, path, **kwargs):
        return await self._request("PUT", path, **kwargs)
    
    async def patch(self, path, **kwargs):
        return await self._request("PATCH", path, **kwargs)
    
    async def delete(self, path, **kwargs):
        return await self._request("DELETE", path, **kwargs)
    
    async def close(self):
        """Close the HTTP client and cleanup resources"""
        if not self._closed:
            print("Closing EPM client...", file=sys.stderr)
            self._closed = True
            try:
                await self.http_client.aclose()
                print("✓ EPM client closed", file=sys.stderr)
            except Exception as e:
                print(f"Error closing EPM client: {e}", file=sys.stderr)

# ----------------------------
# MCP Server Setup
# ----------------------------
app = Server("beyondtrust-epm")
bt_client = None
def get_client() -> BeyondTrustEpmClient:
    global bt_client
    if bt_client is None:
        base_url = os.getenv("BT_EPM_BASE_URL")
        client_id = os.getenv("BT_EPM_CLIENT_ID")
        client_secret = os.getenv("BT_EPM_CLIENT_SECRET")
        missing_vars = []
        if not base_url:
            missing_vars.append("BT_EPM_BASE_URL")
        if not client_id:
            missing_vars.append("BT_EPM_CLIENT_ID")
        if not client_secret:
            missing_vars.append("BT_EPM_CLIENT_SECRET")
        if missing_vars:
            error_msg = f"Missing required environment variables: {', '.join(missing_vars)}"
            print(error_msg, file=sys.stderr)
            raise ValueError(error_msg)
        bt_client = BeyondTrustEpmClient(base_url, client_id, client_secret)
    return bt_client

# ----------------------------
# LIST RESOURCES
# ----------------------------
@app.list_resources()
async def list_resources() -> list[Resource]:
    return [
        Resource(
            uri="epm://computers",
            name="All Computers",
            mimeType="application/json",
            description="List all computers managed by EPM"
        ),
        Resource(
            uri="epm://groups",
            name="All Groups",
            mimeType="application/json",
            description="List all computer groups"
        ),
        Resource(
            uri="epm://policies",
            name="All Policies",
            mimeType="application/json",
            description="List all policies"
        ),
        Resource(
            uri="epm://users",
            name="All Users",
            mimeType="application/json",
            description="List all EPM users"
        ),
        Resource(
            uri="epm://roles",
            name="All Roles",
            mimeType="application/json",
            description="List all user roles"
        ),
        Resource(
            uri="epm://activity-audits",
            name="Activity Audits",
            mimeType="application/json",
            description="List recent activity audit logs"
        ),
        Resource(
            uri="epm://authorization-requests",
            name="Authorization Requests",
            mimeType="application/json",
            description="List authorization requests"
        ),
        Resource(
            uri="epm://admin-access-requests",
            name="Admin Access Requests",
            mimeType="application/json",
            description="List admin access requests"
        ),
    ]

@app.read_resource()
async def read_resource(uri: str) -> str:
    print(f"Reading resource: {uri}", file=sys.stderr)
    client = get_client()
    if uri == "epm://computers":
        result = await client.get("/Computers")
    elif uri == "epm://groups":
        result = await client.get("/Groups")
    elif uri == "epm://policies":
        result = await client.get("/Policies")
    elif uri == "epm://users":
        result = await client.get("/Users")
    elif uri == "epm://roles":
        result = await client.get("/Roles")
    elif uri == "epm://activity-audits":
        result = await client.get("/ActivityAudits")
    elif uri == "epm://authorization-requests":
        result = await client.get("/AuthorizationRequest")
    elif uri == "epm://admin-access-requests":
        result = await client.get("/AdminAccessRequest")
    else:
        raise ValueError(f"Unknown URI: {uri}")
    return json.dumps(result, indent=2)

# ----------------------------
# LIST TOOLS & CALLING TOOLS
# ----------------------------
@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_computers",
            description="List all computers with optional filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "description": "Number of records per page (max 200)", "default": 50},
                    "page_number": {"type": "integer", "description": "Page number", "default": 1},
                    "host": {"type": "string", "description": "Filter by hostname"},
                    "os": {"type": "string", "enum": ["Windows", "Mac"], "description": "Filter by OS"},
                    "authorization_state": {"type": "string", "description": "Filter by authorization state"}
                }
            }
        ),
        Tool(
            name="get_computer_details",
            description="Get detailed information about a specific computer",
            inputSchema={
                "type": "object",
                "properties": {
                    "computer_id": {"type": "string", "description": "Computer ID (GUID format)"}
                },
                "required": ["computer_id"]
            }
        ),
        Tool(
            name="list_groups",
            description="List all computer groups with optional filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "description": "Number of records per page (max 200)", "default": 50},
                    "page_number": {"type": "integer", "description": "Page number", "default": 1},
                    "name": {"type": "string", "description": "Filter by group name"}
                }
            }
        ),
        Tool(
            name="create_group",
            description="Create a new computer group",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Group name"},
                    "description": {"type": "string", "description": "Group description"},
                    "is_default": {"type": "boolean", "description": "Mark as default group", "default": False}
                },
                "required": ["name"]
            }
        ),
        Tool(
            name="list_policies",
            description="List all policies with optional filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "description": "Number of records per page (max 200)", "default": 50},
                    "page_number": {"type": "integer", "description": "Page number", "default": 1},
                    "name": {"type": "string", "description": "Filter by policy name"}
                }
            }
        ),
        Tool(
            name="get_policy_details",
            description="Get detailed information about a specific policy",
            inputSchema={
                "type": "object",
                "properties": {
                    "policy_id": {"type": "string", "description": "Policy ID (GUID format)"}
                },
                "required": ["policy_id"]
            }
        ),
        Tool(
            name="authorize_computers",
            description="Authorize computers to be managed by EPM",
            inputSchema={
                "type": "object",
                "properties": {
                    "computer_ids": {"type": "array", "items": {"type": "string"}, "description": "List of computer IDs to authorize"},
                    "group_id": {"type": "string", "description": "Group ID to assign computers to"}
                },
                "required": ["computer_ids"]
            }
        ),
        Tool(
            name="assign_computers_to_group",
            description="Assign computers to a specific group",
            inputSchema={
                "type": "object",
                "properties": {
                    "group_id": {"type": "string", "description": "Target group ID"},
                    "computer_ids": {"type": "array", "items": {"type": "string"}, "description": "List of computer IDs to assign"}
                },
                "required": ["group_id", "computer_ids"]
            }
        ),
        Tool(
            name="list_users",
            description="List all EPM users with optional filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "description": "Number of records per page (max 200)", "default": 50},
                    "page_number": {"type": "integer", "description": "Page number", "default": 1},
                    "email_address": {"type": "string", "description": "Filter by email address"},
                    "disabled": {"type": "boolean", "description": "Filter by disabled status"}
                }
            }
        ),
        Tool(
            name="create_user",
            description="Create a new EPM user",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_address": {"type": "string", "description": "User email address"},
                    "role_id": {"type": "string", "description": "Role ID to assign to user"},
                    "language": {"type": "string", "description": "User language preference"},
                    "enabled": {"type": "boolean", "description": "Enable the user", "default": True}
                },
                "required": ["email_address", "role_id"]
            }
        ),
        Tool(
            name="get_activity_audits",
            description="Get activity audit logs with filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "description": "Number of records per page (max 200)", "default": 50},
                    "page_number": {"type": "integer", "description": "Page number", "default": 1},
                    "user": {"type": "string", "description": "Filter by user email or API client"},
                    "entity": {"type": "string", "description": "Filter by entity name"},
                    "audit_type": {"type": "string", "description": "Filter by audit type"}
                }
            }
        ),
        Tool(
            name="search_events",
            description="Search EPM events with filters",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {"type": "string", "description": "Start date (ISO format)", "format": "date-time"},
                    "end_date": {"type": "string", "description": "End date (ISO format)", "format": "date-time"},
                    "operating_system": {"type": "string", "description": "Operating system name"},
                    "computer_groups": {"type": "array", "items": {"type": "string"}, "description": "Computer group IDs"},
                    "host_name": {"type": "string", "description": "Host name filter"},
                    "user_name": {"type": "string", "description": "User name filter"}
                },
                "required": ["start_date", "end_date", "operating_system"]
            }
        ),
        Tool(
            name="list_authorization_requests",
            description="List authorization requests with optional filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "decision": {"type": "string", "description": "Filter by decision (Approved, Denied, Pending)"},
                    "created_on": {"type": "string", "description": "Filter by creation date"},
                    "active_only": {"type": "boolean", "description": "Show active requests only", "default": False},
                    "modified_on": {"type": "string", "description": "Filter by modification date"}
                }
            }
        ),
        Tool(
            name="get_authorization_request_details",
            description="Get details of a specific authorization request",
            inputSchema={
                "type": "object",
                "properties": {
                    "system_id": {"type": "string", "description": "Authorization request system ID"}
                },
                "required": ["system_id"]
            }
        ),
        Tool(
            name="list_admin_access_requests",
            description="List admin access requests with optional filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "description": "Number of records per page (max 200)", "default": 50},
                    "page_number": {"type": "integer", "description": "Page number", "default": 1},
                    "decision": {"type": "string", "description": "Filter by decision (Approved, Denied, Pending)"},
                    "created_on": {"type": "string", "description": "Filter by creation date"},
                    "active_only": {"type": "boolean", "description": "Show active requests only", "default": False},
                    "computer_id": {"type": "string", "description": "Filter by computer ID"},
                    "endpoint_user_name": {"type": "string", "description": "Filter by endpoint user name"}
                }
            }
        ),
        Tool(
            name="get_admin_access_request_details",
            description="Get details of a specific admin access request",
            inputSchema={
                "type": "object",
                "properties": {
                    "request_id": {"type": "string", "description": "Admin access request ID (GUID format)"}
                },
                "required": ["request_id"]
            }
        ),
        Tool(
            name="create_admin_access_request",
            description="Create a new admin access request on behalf of a user",
            inputSchema={
                "type": "object",
                "properties": {
                    "computer_id": {"type": "string", "description": "Computer ID (GUID format)"},
                    "duration": {"type": "string", "description": "Duration in seconds for the request"},
                    "user_id": {"type": "string", "description": "User ID"},
                    "user_name": {"type": "string", "description": "User name"},
                    "reason": {"type": "string", "description": "Reason for the request"},
                    "system_id": {"type": "string", "description": "External system ID"},
                    "ticket_id": {"type": "string", "description": "External ticket ID"},
                    "ticket_url": {"type": "string", "description": "External ticket URL"}
                },
                "required": ["computer_id"]
            }
        ),
        Tool(
            name="approve_admin_access_request",
            description="Approve an admin access request",
            inputSchema={
                "type": "object",
                "properties": {
                    "request_id": {"type": "string", "description": "Admin access request ID"},
                    "duration": {"type": "string", "description": "Approval duration in seconds"},
                    "decision_performed_by_user": {"type": "string", "description": "User approving the request"},
                    "message": {"type": "string", "description": "Approval message"},
                    "system_id": {"type": "string", "description": "System ID"},
                    "ticket_id": {"type": "string", "description": "Ticket ID"},
                    "ticket_url": {"type": "string", "description": "Ticket URL"}
                },
                "required": ["request_id", "decision_performed_by_user"]
            }
        ),
        Tool(
            name="deny_admin_access_request",
            description="Deny an admin access request",
            inputSchema={
                "type": "object",
                "properties": {
                    "request_id": {"type": "string", "description": "Admin access request ID"},
                    "decision_performed_by_user": {"type": "string", "description": "User denying the request"},
                    "message": {"type": "string", "description": "Denial message"},
                    "system_id": {"type": "string", "description": "System ID"},
                    "ticket_id": {"type": "string", "description": "Ticket ID"},
                    "ticket_url": {"type": "string", "description": "Ticket URL"}
                },
                "required": ["request_id", "decision_performed_by_user"]
            }
        ),
        Tool(
            name="list_policy_application_groups",
            description="Retrieves a list of applications for a specified policy, filtered by application group and application criteria. Returns application groups with their contained applications. Each group includes: Id, Name, Description, PrimaryUse (Whitelist/Blacklist/Graylist), and Applications array with detailed application definitions including Type, Description, Disabled status, and various matching criteria (FileName, Publisher, ProductName, CommandLine, FileHash, Versions, etc.).",
            inputSchema={
                "type": "object",
                "properties": {
                    "policy_id": {"type": "string", "description": "The unique identifier (UUID) of the policy"},
                    "application_group_name": {"type": "string", "description": "Optional: Filter by application group name"},
                    "application_group_id": {"type": "string", "description": "Optional: Filter by application group ID (UUID)"},
                    "application_description": {"type": "string", "description": "Optional: Filter by application description"},
                    "application_id": {"type": "string", "description": "Optional: Filter by application ID (UUID)"}
                },
                "required": ["policy_id"]
            }
        ),
        Tool(
            name="inspect_file_for_policy",
            description="Extract file properties from a local file to use as EPM policy application criteria. SAFE: Only reads file metadata, never executes the file. Returns file name, size, hashes (SHA1/SHA256), and for Windows PE files (.exe, .dll, .msi, etc.) extracts publisher, product name, file version, product version, and other PE header information. Works on both Windows and Linux.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Absolute path to the file to inspect (e.g., C:\\Program Files\\App\\app.exe or /usr/bin/app)"}
                },
                "required": ["file_path"]
            }
        ),
        Tool(
            name="create_policy_application",
            description="Create, delete, or update applications within application groups in a specified policy. Supported types: bat, cpl, exe, msc, msi, ps1, reg, rpsc, rpss, unex, wsh. To update an existing application, first delete it then create the updated version.",
            inputSchema={
                "type": "object",
                "properties": {
                    "policy_id": {"type": "string", "description": "The unique identifier (UUID) of the policy"},
                    "application_group_id": {"type": "string", "description": "The unique identifier (UUID) of the application group"},
                    "application_type": {"type": "string", "description": "Application type (bat, cpl, exe, msc, msi, ps1, reg, rpsc, rpss, unex, wsh)", "enum": ["bat", "cpl", "exe", "msc", "msi", "ps1", "reg", "rpsc", "rpss", "unex", "wsh"]},
                    "description": {"type": "string", "description": "Application description"},
                    "disabled": {"type": "boolean", "description": "Whether the application is disabled (default: false)"},
                    "application_requires_elevation": {"type": "boolean", "description": "Whether the application requires elevation"},
                    "force_user_rights": {"type": "boolean", "description": "Force user rights (default: false)"},
                    "file_name": {"type": "string", "description": "Optional: File name match value"},
                    "file_name_match_type": {"type": "string", "description": "Optional: Match type for file name (Exact, Contains, StartsWith, EndsWith)", "enum": ["Exact", "Contains", "StartsWith", "EndsWith"]},
                    "file_name_match_case": {"type": "boolean", "description": "Optional: Case-sensitive file name matching"},
                    "command_line": {"type": "string", "description": "Optional: Command line match value"},
                    "command_line_match_type": {"type": "string", "description": "Optional: Match type for command line", "enum": ["Exact", "Contains", "StartsWith", "EndsWith"]},
                    "command_line_match_case": {"type": "boolean", "description": "Optional: Case-sensitive command line matching"},
                    "publisher": {"type": "string", "description": "Optional: Publisher match value"},
                    "publisher_match_type": {"type": "string", "description": "Optional: Match type for publisher", "enum": ["Exact", "Contains", "StartsWith", "EndsWith"]},
                    "publisher_match_case": {"type": "boolean", "description": "Optional: Case-sensitive publisher matching"},
                    "product_name": {"type": "string", "description": "Optional: Product name match value"},
                    "product_name_match_type": {"type": "string", "description": "Optional: Match type for product name", "enum": ["Exact", "Contains", "StartsWith", "EndsWith"]},
                    "product_name_match_case": {"type": "boolean", "description": "Optional: Case-sensitive product name matching"},
                    "file_hash_sha256": {"type": "string", "description": "Optional: SHA256 file hash"},
                    "file_hash_sha1": {"type": "string", "description": "Optional: SHA1 file hash"},
                    "min_file_version": {"type": "string", "description": "Optional: Minimum file version (e.g., 1.0.0.0)"},
                    "max_file_version": {"type": "string", "description": "Optional: Maximum file version"},
                    "min_product_version": {"type": "string", "description": "Optional: Minimum product version"},
                    "max_product_version": {"type": "string", "description": "Optional: Maximum product version"},
                    "drive_type": {"type": "string", "description": "Optional: Drive type filter (e.g., PG_DRIVE_FIXED)"},
                    "parent_process": {"type": "string", "description": "Optional: Parent process ID or special value (e.g., 'Any Application', 'Any Signed Application')"},
                    "parent_process_match_all": {"type": "boolean", "description": "Optional: Match all parents"},
                    "child_processes": {"type": "string", "description": "Optional: Child process ID or special value"},
                    "source_url": {"type": "string", "description": "Optional: Source URL"},
                    "source_url_match_type": {"type": "string", "description": "Optional: Match type for source URL", "enum": ["Exact", "Contains", "StartsWith", "EndsWith"]},
                    "trusted_ownership": {"type": "boolean", "description": "Optional: Enable trusted ownership"},
                    "beyondtrust_zone_exists": {"type": "boolean", "description": "Optional: BeyondTrust zone exists"}
                },
                "required": ["policy_id", "application_group_id", "application_type", "description"]
            }
        ),
    ]

@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    client = get_client()
    try:
        if name == "list_computers":
            params = {}
            if "page_size" in arguments:
                params["Pagination.PageSize"] = arguments["page_size"]
            if "page_number" in arguments:
                params["Pagination.PageNumber"] = arguments["page_number"]
            if "host" in arguments:
                params["Filter.Host"] = arguments["host"]
            if "os" in arguments:
                params["Filter.OS"] = arguments["os"]
            if "authorization_state" in arguments:
                params["Filter.AuthorisationState"] = arguments["authorization_state"]
            result = await client.get("/Computers", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({
                "status": "success",
                "saved_to": file_path,
                "result": result
            }, indent=2))]
        elif name == "get_computer_details":
            computer_id = arguments["computer_id"]
            result = await client.get(f"/Computers/{computer_id}")
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "list_groups":
            params = {}
            if "page_size" in arguments:
                params["Pagination.PageSize"] = arguments["page_size"]
            if "page_number" in arguments:
                params["Pagination.PageNumber"] = arguments["page_number"]
            if "name" in arguments:
                params["Filter.Name"] = arguments["name"]
            result = await client.get("/Groups", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "create_group":
            data = {
                "name": arguments["name"],
                "description": arguments.get("description", ""),
                "isDefault": arguments.get("is_default", False)
            }
            result = await client.post("/Groups", json=data)
            file_path = save_query_results(name, arguments, {"group_id": result})
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "group_id": result}, indent=2))]
        elif name == "list_policies":
            params = {}
            if "page_size" in arguments:
                params["Pagination.PageSize"] = arguments["page_size"]
            if "page_number" in arguments:
                params["Pagination.PageNumber"] = arguments["page_number"]
            if "name" in arguments:
                params["Filter.Name"] = arguments["name"]
            result = await client.get("/Policies", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "get_policy_details":
            policy_id = arguments["policy_id"]
            result = await client.get(f"/Policies/{policy_id}")
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "authorize_computers":
            data = {
                "computerIds": arguments["computer_ids"]
            }
            if "group_id" in arguments:
                data["groupId"] = arguments["group_id"]
            result = await client.post("/Computers/Authorise", json=data)
            file_path = save_query_results(name, arguments, {"task_id": result})
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "task_id": result}, indent=2))]
        elif name == "assign_computers_to_group":
            group_id = arguments["group_id"]
            data = {
                "computerIds": arguments["computer_ids"]
            }
            result = await client.post(f"/Groups/{group_id}/AssignComputers", json=data)
            file_path = save_query_results(name, arguments, {"task_id": result})
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "task_id": result}, indent=2))]
        elif name == "list_users":
            params = {}
            if "page_size" in arguments:
                params["Pagination.PageSize"] = arguments["page_size"]
            if "page_number" in arguments:
                params["Pagination.PageNumber"] = arguments["page_number"]
            if "email_address" in arguments:
                params["Filter.EmailAddress"] = arguments["email_address"]
            if "disabled" in arguments:
                params["Filter.Disabled"] = arguments["disabled"]
            result = await client.get("/Users", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "create_user":
            data = {
                "emailAddress": arguments["email_address"],
                "roleId": arguments["role_id"],
                "enabled": arguments.get("enabled", True)
            }
            if "language" in arguments:
                data["language"] = arguments["language"]
            result = await client.post("/Users", json=data)
            file_path = save_query_results(name, arguments, {"user_id": result})
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "user_id": result}, indent=2))]
        elif name == "get_activity_audits":
            params = {}
            if "page_size" in arguments:
                params["Pagination.PageSize"] = arguments["page_size"]
            if "page_number" in arguments:
                params["Pagination.PageNumber"] = arguments["page_number"]
            if "user" in arguments:
                params["Filter.User"] = arguments["user"]
            if "entity" in arguments:
                params["Filter.Entity"] = arguments["entity"]
            if "audit_type" in arguments:
                params["Filter.AuditType"] = arguments["audit_type"]
            result = await client.get("/ActivityAudits", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "search_events":
            params = {
                "TimePeriod.StartDate": arguments["start_date"],
                "TimePeriod.EndDate": arguments["end_date"],
                "OperatingSystem": arguments["operating_system"]
            }
            if "computer_groups" in arguments:
                params["ComputerGroups"] = arguments["computer_groups"]
            if "host_name" in arguments:
                params["Computers.HostName"] = arguments["host_name"]
            if "user_name" in arguments:
                params["Users.UserName"] = arguments["user_name"]
            result = await client.get("/Events/search", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "list_authorization_requests":
            params = {}
            if "decision" in arguments:
                params["Filter.Decision"] = arguments["decision"]
            if "created_on" in arguments:
                params["Filter.CreatedOn"] = arguments["created_on"]
            if "active_only" in arguments:
                params["Filter.ActiveOnly"] = arguments["active_only"]
            if "modified_on" in arguments:
                params["Filter.ModifiedOn"] = arguments["modified_on"]
            result = await client.get("/AuthorizationRequest", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "get_authorization_request_details":
            system_id = arguments["system_id"]
            result = await client.get(f"/AuthorizationRequest/{system_id}")
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "list_admin_access_requests":
            params = {}
            if "page_size" in arguments:
                params["Pagination.PageSize"] = arguments["page_size"]
            if "page_number" in arguments:
                params["Pagination.PageNumber"] = arguments["page_number"]
            if "decision" in arguments:
                params["Filter.Decision"] = arguments["decision"]
            if "created_on" in arguments:
                params["Filter.CreatedOn"] = arguments["created_on"]
            if "active_only" in arguments:
                params["Filter.ActiveOnly"] = arguments["active_only"]
            if "computer_id" in arguments:
                params["Filter.ComputerId"] = arguments["computer_id"]
            if "endpoint_user_name" in arguments:
                params["Filter.EndpointUserName"] = arguments["endpoint_user_name"]
            result = await client.get("/AdminAccessRequest", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "get_admin_access_request_details":
            request_id = arguments["request_id"]
            result = await client.get(f"/AdminAccessRequest/{request_id}")
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "create_admin_access_request":
            data = {
                "computerId": arguments["computer_id"]
            }
            if "duration" in arguments:
                data["duration"] = arguments["duration"]
            if "user_id" in arguments:
                data["userId"] = arguments["user_id"]
            if "user_name" in arguments:
                data["userName"] = arguments["user_name"]
            if "reason" in arguments:
                data["reason"] = arguments["reason"]
            if "system_id" in arguments:
                data["systemId"] = arguments["system_id"]
            if "ticket_id" in arguments:
                data["ticketId"] = arguments["ticket_id"]
            if "ticket_url" in arguments:
                data["ticketUrl"] = arguments["ticket_url"]
            result = await client.post("/AdminAccessRequest", json=data)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "approve_admin_access_request":
            data = {
                "requestId": arguments["request_id"],
                "decision": "Approved",
                "decisionPerformedByUser": arguments["decision_performed_by_user"]
            }
            if "duration" in arguments:
                data["duration"] = arguments["duration"]
            if "message" in arguments:
                data["message"] = arguments["message"]
            if "system_id" in arguments:
                data["systemId"] = arguments["system_id"]
            if "ticket_id" in arguments:
                data["ticketId"] = arguments["ticket_id"]
            if "ticket_url" in arguments:
                data["ticketUrl"] = arguments["ticket_url"]
            result = await client.post("/AdminAccessRequest/approval", json=data)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "deny_admin_access_request":
            data = {
                "requestId": arguments["request_id"],
                "decision": "Denied",
                "decisionPerformedByUser": arguments["decision_performed_by_user"]
            }
            if "message" in arguments:
                data["message"] = arguments["message"]
            if "system_id" in arguments:
                data["systemId"] = arguments["system_id"]
            if "ticket_id" in arguments:
                data["ticketId"] = arguments["ticket_id"]
            if "ticket_url" in arguments:
                data["ticketUrl"] = arguments["ticket_url"]
            result = await client.post("/AdminAccessRequest/approval", json=data)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "list_policy_application_groups":
            policy_id = arguments["policy_id"]
            params = {}
            if "application_group_name" in arguments:
                params["Filter.ApplicationGroupName"] = arguments["application_group_name"]
            if "application_group_id" in arguments:
                params["Filter.ApplicationGroupId"] = arguments["application_group_id"]
            if "application_description" in arguments:
                params["Filter.ApplicationDescription"] = arguments["application_description"]
            if "application_id" in arguments:
                params["Filter.ApplicationId"] = arguments["application_id"]
            result = await client.get(f"/PolicyEditor/v3/Policy/{policy_id}/Windows/ApplicationGroups", params=params)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        elif name == "inspect_file_for_policy":
            file_path_arg = arguments["file_path"]
            print(f"Inspecting file: {file_path_arg}", file=sys.stderr)
            
            # Call the safe file inspection function
            result = inspect_file_properties(file_path_arg)
            
            # Save results
            output_file = save_query_results(name, arguments, result)
            
            # Build helpful message for user
            msg = {
                "status": "success",
                "saved_to": output_file,
                "inspection_result": result,
                "usage_instructions": {
                    "description": "File inspection completed with EPM-mapped criteria",
                    "how_to_use": "Use the 'epm_application_criteria' fields directly with create_policy_application tool",
                    "example": "For FileName criterion, use: file_name='value', file_name_match_type='Exact'",
                    "note": "Each criterion shows compatible_match_types and recommended_match_type"
                }
            }
            
            return [TextContent(type="text", text=json.dumps(msg, indent=2))]
        elif name == "create_policy_application":
            policy_id = arguments["policy_id"]
            application_group_id = arguments["application_group_id"]
            app_type = arguments["application_type"]
            
            # Build the application definition with required fields
            application_def = {
                "Type": app_type,
                "Description": arguments["description"],
                "Disabled": arguments.get("disabled", False)
            }
            
            # Add optional fields based on what was provided
            if "application_requires_elevation" in arguments:
                application_def["ApplicationRequiresElevation"] = arguments["application_requires_elevation"]
            if "force_user_rights" in arguments:
                application_def["ForceUserRights"] = arguments["force_user_rights"]
                
            # File name matching
            if "file_name" in arguments:
                application_def["FileName"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "MatchType": arguments.get("file_name_match_type", "Contains"),
                    "MatchCase": arguments.get("file_name_match_case", False),
                    "Value": arguments["file_name"]
                }
                
            # Command line matching
            if "command_line" in arguments:
                application_def["CommandLine"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "MatchType": arguments.get("command_line_match_type", "StartsWith"),
                    "MatchCase": arguments.get("command_line_match_case", False),
                    "Value": arguments["command_line"]
                }
                
            # Publisher matching
            if "publisher" in arguments:
                application_def["Publisher"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "MatchType": arguments.get("publisher_match_type", "Contains"),
                    "MatchCase": arguments.get("publisher_match_case", False),
                    "Value": arguments["publisher"]
                }
                
            # Product name matching
            if "product_name" in arguments:
                application_def["ProductName"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "MatchType": arguments.get("product_name_match_type", "Contains"),
                    "MatchCase": arguments.get("product_name_match_case", False),
                    "Value": arguments["product_name"]
                }
                
            # File hashes
            if "file_hash_sha256" in arguments:
                application_def["FileHashSHA256"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "Value": arguments["file_hash_sha256"]
                }
            if "file_hash_sha1" in arguments:
                application_def["FileHashSHA1"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "Value": arguments["file_hash_sha1"]
                }
                
            # Version constraints
            if "min_file_version" in arguments:
                application_def["MinFileVersion"] = {
                    "Disabled": False,
                    "Value": arguments["min_file_version"]
                }
            if "max_file_version" in arguments:
                application_def["MaxFileVersion"] = {
                    "Disabled": False,
                    "Value": arguments["max_file_version"]
                }
            if "min_product_version" in arguments:
                application_def["MinProductVersion"] = {
                    "Disabled": False,
                    "Value": arguments["min_product_version"]
                }
            if "max_product_version" in arguments:
                application_def["MaxProductVersion"] = {
                    "Disabled": False,
                    "Value": arguments["max_product_version"]
                }
                
            # Drive type
            if "drive_type" in arguments:
                application_def["Drive"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "Value": arguments["drive_type"]
                }
                
            # Parent process
            if "parent_process" in arguments:
                application_def["ParentProcess"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "MatchAllParents": arguments.get("parent_process_match_all", False),
                    "Value": arguments["parent_process"]
                }
                
            # Child processes
            if "child_processes" in arguments:
                application_def["ChildProcesses"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "Value": arguments["child_processes"]
                }
                
            # Source URL
            if "source_url" in arguments:
                application_def["SourceURL"] = {
                    "Disabled": False,
                    "DoesNotMatch": False,
                    "MatchType": arguments.get("source_url_match_type", "Exact"),
                    "MatchCase": False,
                    "Value": arguments["source_url"]
                }
                
            # Trusted ownership
            if "trusted_ownership" in arguments:
                application_def["TrustedOwnership"] = {
                    "Disabled": False,
                    "DoesNotMatch": False
                }
                
            # BeyondTrust zone
            if "beyondtrust_zone_exists" in arguments:
                application_def["BeyondTrustZone"] = {
                    "Disabled": False,
                    "Exists": arguments["beyondtrust_zone_exists"]
                }
            
            # Build the request payload
            data = {
                "applicationData": {
                    "ApplicationGroups": {
                        "Edit": [
                            {
                                "Id": application_group_id,
                                "Applications": {
                                    "Add": [application_def]
                                }
                            }
                        ]
                    }
                }
            }
            
            # The PolicyEditor create applications endpoint requires the /Applications suffix
            # See API: /PolicyEditor/v3/Policy/{policyId}/Windows/ApplicationGroups/Applications
            result = await client.post(f"/PolicyEditor/v3/Policy/{policy_id}/Windows/ApplicationGroups/Applications", json=data)
            file_path = save_query_results(name, arguments, result)
            return [TextContent(type="text", text=json.dumps({"status": "success", "saved_to": file_path, "result": result}, indent=2))]
        else:
            error_result = {"error": f"Unknown tool: {name}"}
            save_query_results(name, arguments, error_result)
            return [TextContent(type="text", text=json.dumps(error_result, indent=2))]
    except Exception as e:
        error_msg = f"Error executing {name}: {str(e)}"
        error_result = {"error": error_msg}
        save_query_results(name, arguments, error_result)
        print(error_msg, file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        return [TextContent(type="text", text=json.dumps(error_result, indent=2))]

# ----------------------------
# MAIN RUN
# ----------------------------
async def main():
    """Main entry point with proper cleanup"""
    client = None
    try:
        # Create stdio server context
        async with stdio_server() as (read, write):
            # Initialize client
            client = get_client()
            
            # Create task for running the server
            server_task = asyncio.create_task(
                app.run(read, write, app.create_initialization_options())
            )
            
            # Create task for shutdown monitoring
            shutdown_task = asyncio.create_task(shutdown_event.wait())
            
            # Wait for either server completion or shutdown signal
            done, pending = await asyncio.wait(
                [server_task, shutdown_task],
                return_when=asyncio.FIRST_COMPLETED
            )
            
            # Cancel any pending tasks
            for task in pending:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            
            # Check if server task completed with an error
            if server_task in done:
                try:
                    server_task.result()
                except Exception as e:
                    print(f"Server error: {e}", file=sys.stderr)
                    raise
                    
    except KeyboardInterrupt:
        print("\nShutdown requested via keyboard interrupt", file=sys.stderr)
    except Exception as e:
        print(f"EPM server error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
    finally:
        # Cleanup
        print("Performing cleanup...", file=sys.stderr)
        if client is not None:
            try:
                await client.close()
            except Exception as e:
                print(f"Error during client cleanup: {e}", file=sys.stderr)
        
        # Cancel all remaining tasks
        tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        if tasks:
            print(f"Cancelling {len(tasks)} remaining tasks...", file=sys.stderr)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        
        print("✓ Cleanup complete, exiting", file=sys.stderr)

if __name__ == "__main__":
    print("Starting EPM server...", file=sys.stderr)
    try:
        if sys.platform == "win32":
            # Windows-specific event loop policy for better compatibility
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nEPM server stopped by user", file=sys.stderr)
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)
    finally:
        print("EPM server shutdown complete", file=sys.stderr)
        sys.exit(0)
