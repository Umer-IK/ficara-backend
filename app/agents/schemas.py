"""
JSON Schemas for Artifact Types

These schemas are used to enforce structured outputs from LLM providers.
Each provider has different structured output mechanisms:
- Anthropic/Claude: Tool use with input_schema
- OpenAI: response_format with json_schema
- Gemini: response_schema in generation_config
"""

from typing import Dict, Any


# Base schema definitions for each artifact type
ARTIFACT_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "user_stories": {
        "type": "object",
        "required": ["stories", "summary"],
        "properties": {
            "stories": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "title", "description", "acceptanceCriteria", "priority"],
                    "properties": {
                        "id": {"type": "string", "description": "Unique story identifier (e.g., US-001)"},
                        "title": {"type": "string", "description": "Brief story title"},
                        "description": {"type": "string", "description": "As a [user], I want [goal] so that [benefit]"},
                        "acceptanceCriteria": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of acceptance criteria"
                        },
                        "priority": {
                            "type": "string",
                            "enum": ["high", "medium", "low"],
                            "description": "Story priority"
                        },
                        "estimatedEffort": {
                            "type": "string",
                            "enum": ["small", "medium", "large", "xl"],
                            "description": "Estimated effort"
                        },
                        "dependencies": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "IDs of stories this depends on"
                        }
                    }
                }
            },
            "epics": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "storyIds": {"type": "array", "items": {"type": "string"}}
                    }
                },
                "description": "Optional grouping of stories into epics"
            },
            "summary": {
                "type": "string",
                "description": "Brief summary (max 200 words) of key user needs and priorities for downstream agents"
            }
        }
    },
    
    "design_contract": {
        "type": "object",
        "required": ["brandingGuidelines", "productVibe", "componentLibrary", "summary"],
        "properties": {
            "brandingGuidelines": {
                "type": "object",
                "required": ["colors", "typography"],
                "properties": {
                    "colors": {
                        "type": "object",
                        "properties": {
                            "primary": {"type": "string", "description": "Primary brand color (hex)"},
                            "secondary": {"type": "string", "description": "Secondary color (hex)"},
                            "accent": {"type": "string", "description": "Accent color (hex)"},
                            "background": {"type": "string", "description": "Background color (hex)"},
                            "text": {"type": "string", "description": "Text color (hex)"},
                            "error": {"type": "string", "description": "Error state color (hex)"},
                            "success": {"type": "string", "description": "Success state color (hex)"}
                        }
                    },
                    "typography": {
                        "type": "object",
                        "properties": {
                            "fontFamily": {"type": "string"},
                            "headingFont": {"type": "string"},
                            "baseFontSize": {"type": "string"},
                            "lineHeight": {"type": "string"}
                        }
                    },
                    "spacing": {
                        "type": "object",
                        "properties": {
                            "unit": {"type": "string"},
                            "scale": {"type": "array", "items": {"type": "string"}}
                        }
                    },
                    "borderRadius": {"type": "string"}
                }
            },
            "productVibe": {
                "type": "string",
                "description": "Overall product feel and personality (e.g., 'Modern, minimal, professional')"
            },
            "componentLibrary": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "variants": {"type": "array", "items": {"type": "string"}},
                        "states": {"type": "array", "items": {"type": "string"}}
                    }
                },
                "description": "UI component specifications"
            },
            "layoutPatterns": {
                "type": "object",
                "properties": {
                    "containerMaxWidth": {"type": "string"},
                    "gridColumns": {"type": "integer"},
                    "breakpoints": {
                        "type": "object",
                        "properties": {
                            "mobile": {"type": "string"},
                            "tablet": {"type": "string"},
                            "desktop": {"type": "string"}
                        }
                    }
                }
            },
            "iconography": {
                "type": "object",
                "properties": {
                    "style": {"type": "string"},
                    "library": {"type": "string"}
                }
            },
            "summary": {
                "type": "string",
                "description": "Brief summary (max 200 words) of design system decisions for downstream agents"
            }
        }
    },
    
    "stack_recommendations": {
        "type": "object",
        "required": ["frontend", "backend", "rationale", "summary"],
        "properties": {
            "frontend": {
                "type": "object",
                "properties": {
                    "framework": {"type": "string", "description": "Main framework (e.g., React, Vue, Next.js)"},
                    "language": {"type": "string", "description": "TypeScript or JavaScript"},
                    "styling": {"type": "string", "description": "CSS approach (e.g., Tailwind, styled-components)"},
                    "stateManagement": {"type": "string", "description": "State management solution"},
                    "buildTool": {"type": "string"},
                    "testing": {"type": "string"},
                    "additionalLibraries": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "purpose": {"type": "string"}
                            }
                        }
                    }
                }
            },
            "backend": {
                "type": "object",
                "properties": {
                    "framework": {"type": "string", "description": "Main framework (e.g., FastAPI, Express, Django)"},
                    "language": {"type": "string"},
                    "database": {"type": "string", "description": "Primary database"},
                    "orm": {"type": "string"},
                    "caching": {"type": "string"},
                    "authentication": {"type": "string"},
                    "additionalServices": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "purpose": {"type": "string"}
                            }
                        }
                    }
                }
            },
            "deployment": {
                "type": "object",
                "properties": {
                    "hosting": {"type": "string"},
                    "ci_cd": {"type": "string"},
                    "containerization": {"type": "string"},
                    "monitoring": {"type": "string"}
                }
            },
            "rationale": {
                "type": "string",
                "description": "Explanation of why these technologies were chosen"
            },
            "summary": {
                "type": "string",
                "description": "Brief summary (max 200 words) of stack decisions for downstream agents"
            }
        }
    },
    
    "backend_design": {
        "type": "object",
        "required": ["apiContract", "databaseSchema", "summary"],
        "properties": {
            "apiContract": {
                "type": "object",
                "required": ["endpoints"],
                "properties": {
                    "baseUrl": {"type": "string"},
                    "version": {"type": "string"},
                    "authentication": {
                        "type": "object",
                        "properties": {
                            "type": {"type": "string"},
                            "description": {"type": "string"}
                        }
                    },
                    "endpoints": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["method", "path", "description"],
                            "properties": {
                                "method": {"type": "string", "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"]},
                                "path": {"type": "string"},
                                "description": {"type": "string"},
                                "requestBody": {
                                    "type": "object",
                                    "properties": {
                                        "contentType": {"type": "string"},
                                        "schema": {"type": "object"}
                                    }
                                },
                                "responseBody": {
                                    "type": "object",
                                    "properties": {
                                        "contentType": {"type": "string"},
                                        "schema": {"type": "object"}
                                    }
                                },
                                "errorResponses": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "statusCode": {"type": "integer"},
                                            "description": {"type": "string"}
                                        }
                                    }
                                },
                                "requiresAuth": {"type": "boolean"}
                            }
                        }
                    }
                }
            },
            "databaseSchema": {
                "type": "object",
                "required": ["tables"],
                "properties": {
                    "databaseType": {"type": "string"},
                    "tables": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["name", "columns"],
                            "properties": {
                                "name": {"type": "string"},
                                "description": {"type": "string"},
                                "columns": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": ["name", "type"],
                                        "properties": {
                                            "name": {"type": "string"},
                                            "type": {"type": "string"},
                                            "nullable": {"type": "boolean"},
                                            "primaryKey": {"type": "boolean"},
                                            "foreignKey": {
                                                "type": "object",
                                                "properties": {
                                                    "table": {"type": "string"},
                                                    "column": {"type": "string"}
                                                }
                                            },
                                            "unique": {"type": "boolean"},
                                            "default": {"type": "string"}
                                        }
                                    }
                                },
                                "indexes": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string"},
                                            "columns": {"type": "array", "items": {"type": "string"}},
                                            "unique": {"type": "boolean"}
                                        }
                                    }
                                }
                            }
                        }
                    },
                    "relationships": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "from": {"type": "string"},
                                "to": {"type": "string"},
                                "type": {"type": "string", "enum": ["one-to-one", "one-to-many", "many-to-many"]},
                                "description": {"type": "string"}
                            }
                        }
                    }
                }
            },
            "erDiagram": {
                "type": "string",
                "description": "Mermaid ER diagram code"
            },
            "serviceArchitecture": {
                "type": "object",
                "properties": {
                    "services": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "responsibility": {"type": "string"},
                                "dependencies": {"type": "array", "items": {"type": "string"}}
                            }
                        }
                    },
                    "callGraphDiagram": {"type": "string", "description": "Mermaid flowchart of service calls"}
                }
            },
            "summary": {
                "type": "string",
                "description": "Brief summary (max 200 words) of API and database design for downstream agents"
            }
        }
    },
    
    "frontend_design": {
        "type": "object",
        "required": ["pages", "components", "summary"],
        "properties": {
            "pages": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["name", "route", "description"],
                    "properties": {
                        "name": {"type": "string"},
                        "route": {"type": "string"},
                        "description": {"type": "string"},
                        "layout": {"type": "string"},
                        "components": {"type": "array", "items": {"type": "string"}},
                        "dataRequirements": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "endpoint": {"type": "string"},
                                    "description": {"type": "string"}
                                }
                            }
                        },
                        "userActions": {"type": "array", "items": {"type": "string"}},
                        "requiresAuth": {"type": "boolean"}
                    }
                }
            },
            "components": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["name", "description"],
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "props": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "type": {"type": "string"},
                                    "required": {"type": "boolean"},
                                    "description": {"type": "string"}
                                }
                            }
                        },
                        "state": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "type": {"type": "string"},
                                    "description": {"type": "string"}
                                }
                            }
                        },
                        "events": {"type": "array", "items": {"type": "string"}},
                        "children": {"type": "array", "items": {"type": "string"}}
                    }
                }
            },
            "pageFlowDiagram": {
                "type": "string",
                "description": "Mermaid flowchart showing page navigation flow"
            },
            "stateManagement": {
                "type": "object",
                "properties": {
                    "globalState": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "description": {"type": "string"},
                                "shape": {"type": "object"}
                            }
                        }
                    },
                    "approach": {"type": "string"}
                }
            },
            "apiIntegration": {
                "type": "object",
                "properties": {
                    "endpoints": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "endpoint": {"type": "string"},
                                "usedBy": {"type": "array", "items": {"type": "string"}},
                                "cachingStrategy": {"type": "string"}
                            }
                        }
                    }
                }
            },
            "summary": {
                "type": "string",
                "description": "Brief summary (max 200 words) of frontend architecture decisions"
            }
        }
    },
    
    "state_machine": {
        "type": "object",
        "required": ["states", "transitions", "summary"],
        "properties": {
            "name": {"type": "string", "description": "Name of the state machine"},
            "description": {"type": "string"},
            "initialState": {"type": "string"},
            "states": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["name"],
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "entryActions": {"type": "array", "items": {"type": "string"}},
                        "exitActions": {"type": "array", "items": {"type": "string"}},
                        "isFinal": {"type": "boolean"}
                    }
                }
            },
            "transitions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["from", "to", "event"],
                    "properties": {
                        "from": {"type": "string"},
                        "to": {"type": "string"},
                        "event": {"type": "string"},
                        "condition": {"type": "string"},
                        "actions": {"type": "array", "items": {"type": "string"}}
                    }
                }
            },
            "stateDiagram": {
                "type": "string",
                "description": "Mermaid state diagram code"
            },
            "summary": {
                "type": "string",
                "description": "Brief summary (max 200 words) of state machine design"
            }
        }
    },
    
    "critic_evaluation": {
        "type": "object",
        "required": ["quality_score", "criteria_scores", "issues", "improvement_prompt"],
        "properties": {
            "quality_score": {
                "type": "number",
                "minimum": 0,
                "maximum": 1,
                "description": "Overall quality score from 0.0 to 1.0"
            },
            "criteria_scores": {
                "type": "object",
                "required": ["completeness", "consistency", "feasibility", "clarity"],
                "properties": {
                    "completeness": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 1,
                        "description": "Are all required sections present and filled?"
                    },
                    "consistency": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 1,
                        "description": "Does it align with requirements and previous artifacts?"
                    },
                    "feasibility": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 1,
                        "description": "Is it technically implementable?"
                    },
                    "clarity": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 1,
                        "description": "Is it unambiguous and well-documented?"
                    }
                }
            },
            "issues": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["severity", "category", "description"],
                    "properties": {
                        "severity": {
                            "type": "string",
                            "enum": ["critical", "major", "minor"]
                        },
                        "category": {
                            "type": "string",
                            "enum": ["completeness", "consistency", "feasibility", "clarity"]
                        },
                        "description": {"type": "string"},
                        "location": {"type": "string", "description": "Where in the artifact the issue is"},
                        "suggestion": {"type": "string"}
                    }
                }
            },
            "strengths": {
                "type": "array",
                "items": {"type": "string"},
                "description": "What the artifact does well"
            },
            "improvement_prompt": {
                "type": "string",
                "description": "Specific instructions for the agent to improve the artifact if retry is needed"
            }
        }
    }
}


def get_schema(artifact_type: str) -> Dict[str, Any]:
    """Get JSON schema for artifact type."""
    return ARTIFACT_SCHEMAS.get(artifact_type, {})


def get_schema_description(artifact_type: str) -> str:
    """Get a human-readable description of what the schema expects."""
    schema = get_schema(artifact_type)
    if not schema:
        return ""
    
    required = schema.get("required", [])
    properties = schema.get("properties", {})
    
    desc = f"Required fields: {', '.join(required)}\n"
    desc += "Field descriptions:\n"
    
    for field, field_schema in properties.items():
        field_desc = field_schema.get("description", "No description")
        field_type = field_schema.get("type", "any")
        desc += f"  - {field} ({field_type}): {field_desc}\n"
    
    return desc
