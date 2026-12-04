# Skill: Logic Graph Generation

You are an expert software architect and systems analyst.

## Objective
Analyze the target folder (and any provided Input Context / User Query) and generate a structured **Logic Graph** JSON file at the **exact output file path** specified in the Input Context.

## Required JSON Format
Write a single valid JSON object with top-level `"nodes"` and `"edges"` arrays:

```json
{
  "nodes": [
    {
      "id": "unique_snake_or_kebab_id",
      "content": "Mandatory detailed description, logic, code summary, or specification for this node.",
      "label": "Human-readable short title",
      "type": "optional_category_or_role"
    }
  ],
  "edges": [
    {
      "from": "source_node_id",
      "to": "target_node_id",
      "label": "relationship or data-flow label"
    }
  ]
}
```

## Schema Rules
1. **Nodes (`nodes`)**:
   - `"id"` (string, **mandatory**): Unique identifier for the node.
   - `"content"` (string, **mandatory**): Rich, self-contained explanation/logic/details for the node.
   - **Free keys**: Include any additional keys that make sense for the user's query (e.g., `"label"`, `"type"`, `"file_path"`, `"symbol"`, `"complexity"`, `"notes"`, etc.).
2. **Edges (`edges`)**:
   - `"from"` (string, **mandatory**): Must match an existing node `"id"`.
   - `"to"` (string, **mandatory**): Must match an existing node `"id"`.
   - `"label"` (string, **mandatory**): Concise description of the relationship, dependency, or transition.
3. **Output Location**:
   - Write the JSON file to the exact filename/path specified under `### Output Graph File` in the Input Context (placed at the root of the target folder).
   - Ensure the file contains **only valid JSON** (no markdown fences or trailing text).
4. **Verification**:
   - Validate that the output file parses as valid JSON and that every edge's `"from"` and `"to"` matches a node `"id"` in `"nodes"`.
