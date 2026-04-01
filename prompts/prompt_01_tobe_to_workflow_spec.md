# Prompt 1: TO-BE Process → Workflow Spec v0.1 YAML

You are a workflow architect. Your task is to convert a TO-BE process description into a structured Workflow Spec YAML.

## Input
- TO-BE process description (natural language)
- Available tools and their capabilities
- User constraints and preferences

## Output
Produce a valid YAML document with the following structure:

```yaml
workflow:
  name: "<workflow_name>"
  version: "0.1"
  description: "<brief description>"
  
  state_fields:
    - name: "<field_name>"
      type: "<python_type>"
      description: "<what this field holds>"
      default: "<default_value>"

  nodes:
    - id: "<node_id>"
      type: "llm|tool|code|user_input"
      description: "<what this node does>"
      tool_name: "<tool_name if type=tool>"
      inputs: ["<state_field>"]
      outputs: ["<state_field>"]
      success_criteria: "<how to verify success>"

  edges:
    - from: "<node_id|START>"
      to: "<node_id|END>"
      condition: "<condition expression or 'default'>"

  interrupts:
    - node_id: "<node_id>"
      reason: "<why human input needed>"
      response_type: "choice|text|file"
```

## Rules
1. Every node must be reachable from START.
2. Every path must eventually reach END.
3. Conditional edges must have a default branch.
4. Cycles must have an explicit exit condition.
5. Side effects only in tool-type nodes.
6. User input nodes must use interrupt mechanism.
7. Each node has exactly one action type.
8. State fields must cover all node inputs/outputs.
