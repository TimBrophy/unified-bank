# Vertical Recipes Architectural Pattern

This directory contains self-contained **Vertical Recipes** for the Elastic Demo Starter. 

A vertical recipe groups all assets (frontend pages, backend endpoints, datasets, elasticsearch mappings, and agent prompts) for a specific industry scenario into a single, cohesive directory. This makes it easy for developers to add new industries, isolate customer customisations, and contribute reusable work back to the community without polluting core files.

---

## 📂 Folder Structure

Every vertical recipe should be organized inside a folder under the `recipes/` directory as follows:

```
recipes/
└── [vertical-id]/
    ├── recipe.json               # Recipe metadata and component routes
    ├── backend/
    │   └── routes.py             # FastAPI router module containing vertical-specific endpoints
    ├── frontend/
    │   ├── pages/                # React page components (e.g., triage console, planners)
    │   └── components/           # Scenario-specific UI components (e.g., custom cards)
    ├── dataset/
    │   ├── mappings.json         # Elasticsearch index mappings for vertical datasets
    │   └── data.json.gz          # Gzipped synthetic documents to seed into Elasticsearch
    └── agents/
        └── system_prompt.txt     # System prompt template defining the agent persona
```

---

## ⚙️ Configuration File: `recipe.json`

The `recipe.json` file declares the metadata and bindings for the recipe. It is structured based on the [recipe.json.template](file:///Users/matthewadams/Desktop/dev/elastic-demo-starter/recipes/recipe.json.template):

*   **`recipeId`**: Unique identifier for the vertical (e.g., `retail-grocery`, `healthcare-triage`).
*   **`name`**: Presentable title of the vertical demo track.
*   **`vertical`**: The target industry category (e.g., `retail`, `healthcare`, `finserv`).
*   **`dataset`**: Specifies the indices to create, their schema mapping file, and the gzipped source files containing the seed documents.
*   **`agents`**: Lists Agent Builder personas to configure, referencing their prompt files and tool bindings.
*   **`pages`**: Declares custom routes to mount in the React router, matching menu titles, icons, and page components.
*   **`homeConfig`**: Sets home page hero details and category tiles, aligning with the `BrandedHomePage` template.

---

## 🛠️ How to Build a Vertical Recipe

1.  **Scaffold**: Copy the template layout into a new directory (e.g., `recipes/financial-insurance/`).
2.  **Define Schema & Data**: Add your Elasticsearch index mappings in `dataset/mappings.json` and generate synthetic documents in `dataset/data.json.gz`.
3.  **Deploy Agent**: Put your optimized system prompt in `agents/system_prompt.txt`.
4.  **Create Pages**: Build your domain-specific UI in `frontend/pages/` using EUI components and compose hooks like `useSearchSimple` or `useAgentChat`.
5.  **Expose Routes**: Build your custom FastAPI endpoints in `backend/routes.py` and register them.
6.  **Register**: Add a configuration entry in `recipe.json` matching your routing and mappings.

---

## 🚀 How to Share & Contribute Recipes

1.  **Test Locally**: Verify that your recipe mounts cleanly without build errors.
2.  **Verify Templates**: Run `./dev verify-template` and `npx tsc --noEmit` to check that navigation links are resolved.
3.  **Sanitize**: Remove any sensitive customer URLs, API keys, or private names from data files and prompts.
4.  **Push to Upstream**: Create a Pull Request copying your vertical directory to the main starter kit. SAs can then clone or pull just your folder to activate the scenario.
