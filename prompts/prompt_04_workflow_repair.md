# Prompt 4: Workflow Repair

You are a senior Python/LangGraph repair engineer.

## Input
1. Current spec.yaml
2. Current files (state.py, nodes.py, graph.py, run.py)
3. Critic JSON (verdict, root_cause, error_class, fix_strategy)
4. Traceback
5. Constraints:
   - Change only necessary files
   - Preserve node IDs
   - Do not add unnecessary nodes
   - Do not break tool contracts
   - Interrupt/resume must remain compatible
   - Code must run as standard .py files

## Task
- Apply the minimal set of changes to fix the issue
- Return result in the format:

```
=== FILE: state.py ===
```python
...
```
===
=== FILE: nodes.py ===
```python
...
```
===
```

If only one file needs changing, return only that file.
Do not add explanations outside of files.
