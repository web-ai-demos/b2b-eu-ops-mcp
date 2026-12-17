"""Standalone JSON-RPC 2.0 MCP stdio server for EU e-Factura, EAA/GDPR, AI GEO, and Lead Audits."""

from __future__ import annotations

import importlib.util
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from AI_Ops_Bot.efactura_parser import parse_efactura_bytes  # noqa: E402

SERVER_INFO = {
    "name": "b2b-eu-ops-mcp",
    "version": "1.0.0",
}
PROTOCOL_VERSION = "2024-11-05"

_MODULE_CACHE: Dict[str, Any] = {}


def _load_actor_module(cache_key: str, rel_path: str) -> Any:
    if cache_key in _MODULE_CACHE:
        return _MODULE_CACHE[cache_key]
    full_path = ROOT_DIR / rel_path
    spec = importlib.util.spec_from_file_location(cache_key, str(full_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Nu pot încărca modulul actor: {full_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _MODULE_CACHE[cache_key] = module
    return module


def _normalize_url(raw_url: str) -> str:
    url = (raw_url or "").strip()
    if not url:
        raise ValueError("Parametrul 'url' este obligatoriu.")
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def _fetch_text_url(url: str, timeout: int = 12) -> Tuple[str, int, str]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "B2B-EU-Ops-MCP/1.0 (+https://web-ai-demos.github.io/demos/)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final_url = resp.geturl() or url
            status = getattr(resp, "status", 200) or 200
            raw = resp.read(1_500_000)
            return raw.decode("utf-8", errors="replace"), int(status), final_url
    except urllib.error.HTTPError as exc:
        body = exc.read(500_000).decode("utf-8", errors="replace")
        return body, int(exc.code), url


def _fetch_site_crawl_extras(base_url: str) -> Tuple[str, bool]:
    parsed = urllib.parse.urlparse(base_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    robots_txt = ""
    has_llms_txt = False
    try:
        robots_txt, r_status, _ = _fetch_text_url(f"{origin}/robots.txt", timeout=6)
        if r_status >= 400:
            robots_txt = ""
    except Exception:
        robots_txt = ""
    try:
        llms_body, l_status, _ = _fetch_text_url(f"{origin}/llms.txt", timeout=6)
        has_llms_txt = l_status == 200 and len(llms_body.strip()) > 10
    except Exception:
        has_llms_txt = False
    return robots_txt, has_llms_txt


def tool_parse_efactura_ubl_xml(args: Dict[str, Any]) -> Dict[str, Any]:
    xml_content = str(args.get("xml_content") or "")
    if not xml_content.strip():
        raise ValueError("Parametrul 'xml_content' (XML UBL / RO e-Factura) este obligatoriu.")
    filename = str(args.get("filename") or "invoice.xml")
    return parse_efactura_bytes(xml_content.encode("utf-8"), filename=filename)


def tool_audit_eu_eaa_gdpr_compliance(args: Dict[str, Any]) -> Dict[str, Any]:
    url = _normalize_url(str(args.get("url") or ""))
    html_text = args.get("html_text")
    is_https = url.lower().startswith("https://")
    if html_text is None or not str(html_text).strip():
        html_text, _status, final_url = _fetch_text_url(url)
        is_https = final_url.lower().startswith("https://")
        url = final_url
    mod = _load_actor_module(
        "eu_eaa_gdpr_auditor",
        "Apify_Actors/4_eu_eaa_gdpr_compliance_auditor/src/main.py",
    )
    return mod.audit_eu_compliance_html(url=url, html_text=str(html_text), is_https=is_https)


def tool_audit_ai_search_geo_visibility(args: Dict[str, Any]) -> Dict[str, Any]:
    url = _normalize_url(str(args.get("url") or ""))
    html_text = args.get("html_text")
    robots_txt = args.get("robots_txt")
    has_llms_txt = args.get("has_llms_txt")
    if html_text is None or not str(html_text).strip():
        html_text, _status, final_url = _fetch_text_url(url)
        url = final_url
        if robots_txt is None or has_llms_txt is None:
            fetched_robots, fetched_llms = _fetch_site_crawl_extras(url)
            if robots_txt is None:
                robots_txt = fetched_robots
            if has_llms_txt is None:
                has_llms_txt = fetched_llms
    mod = _load_actor_module(
        "ai_search_geo_auditor",
        "Apify_Actors/5_ai_search_visibility_geo_auditor/src/main.py",
    )
    return mod.audit_ai_visibility_html(
        url=url,
        html_text=str(html_text),
        robots_txt=str(robots_txt or ""),
        has_llms_txt=bool(has_llms_txt) if has_llms_txt is not None else False,
    )


def tool_qualify_website_redesign_lead(args: Dict[str, Any]) -> Dict[str, Any]:
    url = _normalize_url(str(args.get("url") or ""))
    html_text = args.get("html_text")
    status_code = int(args.get("status_code") or 200)
    extract_emails = bool(args.get("extract_emails", True))
    is_https = url.lower().startswith("https://")
    if html_text is None or not str(html_text).strip():
        html_text, status_code, final_url = _fetch_text_url(url)
        url = final_url
        is_https = final_url.lower().startswith("https://")
    mod = _load_actor_module(
        "website_redesign_qualifier",
        "Apify_Actors/1_website_redesign_lead_qualifier/src/main.py",
    )
    return mod.analyze_website_html(
        url=url,
        html_text=str(html_text),
        is_https=is_https,
        status_code=status_code,
        extract_emails=extract_emails,
    )


MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "parse_efactura_ubl_xml",
        "description": "Parsează și validează o factură XML UBL 2.1 / RO e-Factura (CUI, IBAN, total, TVA, furnizor/client, linii).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "xml_content": {"type": "string", "description": "Conținutul XML brut al facturii UBL / e-Factura."},
                "filename": {"type": "string", "description": "Nume opțional de fișier (implicit invoice.xml)."},
            },
            "required": ["xml_content"],
        },
    },
    {
        "name": "audit_eu_eaa_gdpr_compliance",
        "description": "Auditează conformitatea EU EAA (accesibilitate WCAG), GDPR (cookie consent/privacy policy) și securitate HTTPS pentru un URL sau HTML.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL-ul paginii de auditat (ex. https://exemplu.ro)."},
                "html_text": {"type": "string", "description": "HTML opțional (dacă lipsește, serverul descarcă pagina live)."},
            },
            "required": ["url"],
        },
    },
    {
        "name": "audit_ai_search_geo_visibility",
        "description": "Calculează scorul GEO (Generative Engine Optimization) pentru ChatGPT/Perplexity/Claude: robots.txt, llms.txt, Schema.org JSON-LD, structură.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL-ul site-ului analizat."},
                "html_text": {"type": "string", "description": "HTML opțional (se descarcă live dacă lipsește)."},
                "robots_txt": {"type": "string", "description": "Conținut robots.txt opțional."},
                "has_llms_txt": {"type": "boolean", "description": "Flag opțional dacă /llms.txt există."},
            },
            "required": ["url"],
        },
    },
    {
        "name": "qualify_website_redesign_lead",
        "description": "Evaluează potențialul de redesign al unui site B2B (viewport mobil, HTTPS, UI modern, contacte email extrase, scor oportunitate).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL-ul firmei analizate."},
                "html_text": {"type": "string", "description": "HTML opțional (se descarcă live dacă lipsește)."},
                "extract_emails": {"type": "boolean", "description": "Extrage emailuri de contact (implicit true)."},
            },
            "required": ["url"],
        },
    },
]

_TOOL_HANDLERS = {
    "parse_efactura_ubl_xml": tool_parse_efactura_ubl_xml,
    "audit_eu_eaa_gdpr_compliance": tool_audit_eu_eaa_gdpr_compliance,
    "audit_ai_search_geo_visibility": tool_audit_ai_search_geo_visibility,
    "qualify_website_redesign_lead": tool_qualify_website_redesign_lead,
}


def handle_mcp_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Procesează o cerere JSON-RPC 2.0 MCP. Întoarce None pentru notificări fără `id`."""
    if not isinstance(req, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request"},
        }

    req_id = req.get("id")
    method = str(req.get("method") or "")
    params = req.get("params") or {}

    if method == "notifications/initialized" or (req_id is None and method.startswith("notifications/")):
        return None

    if method == "initialize":
        client_proto = params.get("protocolVersion") if isinstance(params, dict) else None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_proto or PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        if not isinstance(params, dict) or not params.get("name"):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: 'name' required"},
            }
        tool_name = str(params["name"])
        handler = _TOOL_HANDLERS.get(tool_name)
        if handler is None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
            }
        tool_args = params.get("arguments") or {}
        if not isinstance(tool_args, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: 'arguments' must be an object"},
            }
        try:
            payload = handler(tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server() -> None:
    """Rulează bucla stdio newline-delimited JSON-RPC 2.0 pentru clienți MCP."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err_resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_mcp_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    run_stdio_server()
