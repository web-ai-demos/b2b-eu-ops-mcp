# B2B & EU Ops MCP Server (`b2b-eu-ops-mcp`)

Standalone Model Context Protocol (MCP) server built with zero external runtime overhead (Python 3.10+ stdlib JSON-RPC 2.0 over `stdio`) for Claude Desktop, Cursor, Windsurf, Smithery.ai, and Glama.ai.

## Included Tools
1. **`parse_efactura_ubl_xml`**: Parses Romanian / EU UBL 2.1 e-Factura XML files into clean JSON (supplier/customer CUI, IBAN, tax breakdown, totals, line items).
2. **`audit_eu_eaa_gdpr_compliance`**: Audits any URL or HTML snapshot against European Accessibility Act (EAA / WCAG), GDPR cookie/privacy compliance, and HTTPS best practices.
3. **`audit_ai_search_geo_visibility`**: Scores AI search discoverability (ChatGPT, Perplexity, Claude) by checking `robots.txt` bot rules, `llms.txt`, JSON-LD Schema.org, and semantic structure.
4. **`qualify_website_redesign_lead`**: Scores B2B websites on mobile responsiveness, UI freshness, HTTPS, and extracts contact email addresses.

## Local & Client Setup
Add this to `claude_desktop_config.json` or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "b2b-eu-ops-mcp": {
      "command": "python",
      "args": ["-m", "MCP_Server_Suite.mcp_b2b_server"]
    }
  }
}
```

## Pro Bundles & Hosted SaaS Support
Need bulk automation, white-label agency PDFs, or managed deployment?
- Pro Toolkits & Templates: https://acghitza.gumroad.com/
- Done-For-You Integration & Audit Checkout: https://buy.stripe.com/eVqcMY3ribYA98Md0Y1RC01
- Web Tools Portal: https://web-ai-demos.github.io/demos/
