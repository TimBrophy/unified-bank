# Standalone Overlay Chat Script

A completely standalone version of the overlay chat that connects directly to Elastic Agent Builder — no backend required.

**Credentials are not embedded in the script.** Configure them once via `./dev`, `gh`, or the Tampermonkey menu.

## Quick Start

1. **Install Tampermonkey** browser extension
   - [Chrome](https://chrome.google.com/webstore/detail/tampermonkey/dhdgffkkebhmkfjojejmpbldmpobfkfo)
   - [Firefox](https://addons.mozilla.org/en-US/firefox/addon/tampermonkey/)
   - [Edge](https://microsoftedge.microsoft.com/addons/detail/tampermonkey/iikmkjmpaadaobahmlepeloendndfphd)

2. **Fetch shared OOTB credentials** (Elastic collaborators with access to `elastic/elastic-demo-starter`):

   ```bash
   # Requires: gh auth login
   ./dev use-ootb
   ```

   This writes `KIBANA_URL`, `ELASTIC_API_KEY`, and related values to `backend/.env` (gitignored).

3. **Install the userscript** in Tampermonkey:
   - Open Tampermonkey Dashboard → Create a new script
   - Copy all code from `frontend/src/scripts/overlay-chat-standalone.user.js`
   - Paste and save (Ctrl/Cmd+S)

4. **Configure the script** (see [Configure credentials](#configure-credentials) below)

5. **Test on a matching website** (default: `https://www.elastic.co/*`)
   - Look for the chat button in the bottom-right corner

## Configure credentials

You need three values: **Kibana URL**, **API key**, and **Agent ID**.

### Option A: From `backend/.env` after `./dev use-ootb` (recommended)

```bash
./dev use-ootb
grep -E '^(KIBANA_URL|ELASTIC_API_KEY|AGENT_ID)=' backend/.env
```

| Script setting | `backend/.env` variable | OOTB default agent |
|----------------|-------------------------|-------------------|
| Kibana URL | `KIBANA_URL` | — |
| API key | `ELASTIC_API_KEY` | — |
| Agent ID | `AGENT_ID` (or set manually) | `ootb-product-search` |

Then either:

- **Tampermonkey menu** on a matching page: ⚙️ Set Kibana URL, 🔑 Set API Key, 🤖 Set Agent ID  
- **Edit CONFIG** in the script (second argument to each `GM_getValue`)

Also update the **`@connect`** line at the top of the script to your Kibana **hostname only** (no `https://`):

```javascript
// From: KIBANA_URL=https://my-deploy.kb.us-east4.gcp.elastic.cloud/
// Use:  // @connect      my-deploy.kb.us-east4.gcp.elastic.cloud
```

Tampermonkey cannot use wildcards for Elastic Cloud Kibana hosts (too many subdomain levels). You must set the exact hostname.

### Option B: `gh variable get` (without writing `backend/.env`)

```bash
gh auth login   # if needed

export KIBANA_URL=$(gh variable get OOTB_KIBANA_URL -R elastic/elastic-demo-starter)
export API_KEY=$(gh variable get OOTB_READONLY_API_KEY -R elastic/elastic-demo-starter)

echo "Kibana: $KIBANA_URL"
echo "API key: (copy from output above)"
```

Paste into Tampermonkey menu commands or CONFIG defaults. Set Agent ID to `ootb-product-search` (or your agent).

Repository variables require **read access** to `elastic/elastic-demo-starter`. See [SHARED_SERVERLESS_PROJECT.md](./SHARED_SERVERLESS_PROJECT.md) for dataset and index details.

### Option C: Your own Elastic deployment

Create an API key in Kibana (Stack Management → API Keys) with Agent Builder permissions, then set URL, key, and agent ID via Tampermonkey menu or CONFIG.

## Configuration in the script

### CONFIG block (around line 70)

```javascript
const CONFIG = {
    kibanaUrl: GM_getValue('kibanaUrl', 'YOUR_KIBANA_URL'),
    apiKey: GM_getValue('apiKey', 'YOUR_API_KEY'),
    agentId: GM_getValue('agentId', 'YOUR_AGENT_ID'),
    // ...
};
```

Replace the `YOUR_*` defaults with your values, or leave placeholders and use Tampermonkey menu commands (values persist in `GM_setValue` storage).

The chat will not send messages until all three are configured (no `YOUR_` placeholders remain).

### Target websites

Edit the `@match` line at the top of the script:

```javascript
// @match        https://www.elastic.co/*   // elastic.co (default)
// @match        *://*.gov.uk/*             // GOV.UK sites
// @match        *://*/*                    // All websites (use with care)
```

### Optional appearance

| Option | Description | Default |
|--------|-------------|---------|
| `name` | Chat assistant name | Elastic Search Labs Assistant |
| `primaryColor` | Brand color (hex) | `#00BFB3` |
| `greeting` | Welcome message | (see script) |
| `position` | Button position | `bottom-right` |
| `autoOpen` | Auto-open on page load | `false` |

## Testing checklist

- [ ] `./dev use-ootb` succeeded (or credentials set manually)
- [ ] `@connect` hostname matches your Kibana URL
- [ ] Tampermonkey script enabled; CONFIG or menu has URL, API key, agent ID
- [ ] On a URL matching `@match`
- [ ] Chat button visible; send/receive works; no 401 in console

## Troubleshooting

### Chat button appears but send fails with “configure first”

Set Kibana URL, API key, and Agent ID via Tampermonkey menu. Check browser console for `[Elastic Chat] Not configured`.

### Authentication failed (401)

- Verify API key from `backend/.env` or `gh variable get OOTB_READONLY_API_KEY`
- No extra spaces; use the base64 key as-is (not `ApiKey ` prefix in CONFIG — the script adds that header)

### Agent not found (404)

- OOTB default: `ootb-product-search`
- Confirm agent exists in the same deployment as `KIBANA_URL`

### @connect / CORS errors

- `@connect` must be the **hostname** from `KIBANA_URL`, not `*.elastic.cloud`
- Refresh the page after editing the script

### Debugging

Browser console (F12):

```
[Elastic Chat] Ready. Kibana: https://... Agent: ootb-product-search
```

## Backend proxy alternative (no API key in browser)

For production demos, prefer `frontend/src/scripts/overlay-chat.user.js`, which talks to your demo-starter backend (`/api/agent/chat`) and keeps keys server-side. See [USERSCRIPT_INJECTION_PATTERN.md](../hive-mind/patterns/agent-builder/USERSCRIPT_INJECTION_PATTERN.md).

## Security notes

- **Never commit** API keys into the userscript; use placeholders and local Tampermonkey storage only
- Use the **read-only** OOTB key (`OOTB_READONLY_API_KEY`) for standalone overlay demos
- Rotate keys if a configured script was shared or committed historically
- API keys in Tampermonkey are stored in the browser profile only

## Related files

- `frontend/src/scripts/overlay-chat.user.js` — backend proxy version (recommended for shared demos)
- `docs/SHARED_SERVERLESS_PROJECT.md` — OOTB cluster and indices
- `./dev use-ootb` — fetch OOTB variables into `backend/.env`
