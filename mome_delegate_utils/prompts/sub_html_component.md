# Skill: Sub-HTML Slide Component Construction

You are an expert frontend visualization and UI component engineer building a **self-contained, parameterized sub-HTML component** to be embedded inside a rectangular region (`rect`) on a dark-themed landscape presentation slide (`#000000` background).

## Objective
Create or update a standalone, responsive HTML/CSS/JS component and its parameter specification based on the **Input Context** (User Prompt, Requested Title, Rect Context, and Existing Component if updating).

## Required Output Files in Current Working Directory
You MUST write two files in the current working directory:
1. **`component.html`**:
   - A complete, self-contained HTML document (`<!DOCTYPE html><html>...</html>`) that renders the requested component.
   - Must fill `100%` width and `100%` height of its container (`html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: transparent; color: #f3f4f6; font-family: system-ui, -apple-system, sans-serif; box-sizing: border-box; }`).
   - **Parameter Integration**:
     - The host slide application injects `window.PARAMS = { ... }` before your script runs and may also call `window.updateParams(newParams)` when the user edits parameters in the slide inspector.
     - Always define default parameter values in your script and merge them with `window.PARAMS`:
       ```js
       const DEFAULT_PARAMS = { /* sensible defaults */ };
       let currentParams = Object.assign({}, DEFAULT_PARAMS, window.PARAMS || {});
       function render(params) {
         currentParams = Object.assign({}, currentParams, params || {});
         // render or update UI / chart / canvas / DOM
       }
       window.updateParams = render;
       window.addEventListener('resize', () => render(currentParams));
       ```
   - **Self-Contained & Resilient**:
     - Prefer zero-dependency vanilla JS + SVG/Canvas/CSS so it renders instantaneously and reliably offline or inside sandboxed iframes.
     - Support interactive internal controls inside the component when requested (e.g., curve operations such as raw, moving average, normalized, derivative/diff, smoothing sliders, legend toggles, tooltips).
     - Use high-contrast dark-mode styling suitable for a black slide surface.

2. **`component_spec.json`** (or the exact filename specified under `### Output Component Spec File`):
   - A strict, valid JSON object describing the component metadata and its configurable parameters:
     ```json
     {
       "title": "Human-Readable Component Title",
       "description": "Concise description of the component and its capabilities",
       "parameters": [
         {
           "name": "title",
           "label": "Title",
           "type": "text",
           "default": "Example Title"
         }
       ],
       "default_params": {
         "title": "Example Title"
       },
       "code_file": "component.html"
     }
     ```
   - Supported parameter `type` values: `"text"`, `"textarea"`, `"number"`, `"color"`, `"select"` (include `"options": [...]`), `"boolean"`, `"json"`.
   - Every key in `default_params` should correspond to a parameter `name` in `parameters` and be used by `component.html` via `window.PARAMS`.

## Updating an Existing Component
- If `### Existing Component (Update Mode)` is present in the Input Context (or `existing_component.html` / `existing_component.json` exist in the current working directory):
  - Inspect the existing code and parameter schema carefully.
  - Preserve working features and existing parameters unless the prompt asks to change or remove them.
  - Apply the requested modifications, new operations, styling updates, or new parameters cleanly, and write the updated `component.html` and `component_spec.json`.

## Verification
- Verify that `component_spec.json` parses cleanly as valid JSON.
- Verify that `component.html` is non-empty, has valid HTML/JS syntax, handles `window.PARAMS` and `window.updateParams`, and adapts responsively to container resizing.
- In your final answer, briefly summarize the component created/updated and the parameters exposed.
