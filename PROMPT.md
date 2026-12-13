# Prompt for an AI agent using Playwright (Playwright MCP, Claude, Copilot agent mode)

Copy everything in the box below into the agent's chat.

```
Using the Playwright browser tools, run this flow in a visible Chromium window
(1440x900, en-US). Take a screenshot after each numbered step.

1. Launch the Disney Store: open https://www.disneystore.com/ .
   If a cookie banner appears, click "Reject All". Close any promo or sign-up pop-up.
2. Search for "Mickey ears": use the search box in the header, type the text,
   press Enter, and wait for the product results grid.
3. Select one: open the first in-stock product whose name contains "Ear".
   Report the product name and price.
4. Add it to the cart and go to checkout: if a size or option is required,
   pick the first available one. Click "Add to Bag" and wait for the
   confirmation. Open the bag, click "Checkout", and stop when the
   checkout (or "continue as guest" / sign-in) page loads.

Rules:
- STOP at the checkout page. Do not enter an address, email or payment
  details, and do not place an order.
- If you see a CAPTCHA or "access denied" page, stop and tell me.
- At the end, generate a Playwright Python (pytest) test that reproduces the
  same steps, using get_by_role / get_by_label locators wherever possible.
```

## Setting up Playwright MCP (optional)

To let an AI agent drive the browser, add the Playwright MCP server (needs Node.js):

```json
{
  "mcpServers": {
    "playwright": { "command": "npx", "args": ["@playwright/mcp@latest"] }
  }
}
```

- **VS Code (Copilot agent mode):** put this in `.vscode/mcp.json`, using the key `"servers"` instead of `"mcpServers"`.
- **Claude Code:** run `claude mcp add playwright npx @playwright/mcp@latest`.
