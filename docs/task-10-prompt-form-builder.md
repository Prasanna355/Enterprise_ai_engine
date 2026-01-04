# Task 10: Building a Prompt-Driven React Form Builder

## Question

You are asked to build a React-based dynamic form builder where forms are generated using AI prompts instead of hardcoded UI. Explain your approach to convert prompts into structured form schemas (JSON), render schemas into reusable React components, generate validation rules dynamically, and enforce enterprise standards (security, consistency, governance).

---

## 1. Converting Prompts into Structured Form Schemas

### 1.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│              PROMPT-TO-FORM CONVERSION PIPELINE                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────┐                                           │
│   │ User Prompt     │  "Create an invoice form with vendor,     │
│   │                 │   amount, due date, and line items"       │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Prompt Parser   │  Extract intent and requirements          │
│   │                 │                                            │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ LLM Processing  │  Generate structured JSON schema          │
│   │ (GPT-4/Claude)  │                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Schema Validator│  Validate against JSON Schema spec        │
│   │                 │                                            │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Form Schema     │  Validated JSON Schema                    │
│   │ (JSON)          │                                            │
│   └─────────────────┘                                           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Prompt Processing

```python
class PromptToSchemaConverter:
    def __init__(self, llm_client):
        self.llm = llm_client
        self.schema_validator = JSONSchemaValidator()

    async def convert(self, user_prompt: str) -> dict:
        """
        Convert natural language prompt to JSON form schema
        """
        # System prompt for schema generation
        system_prompt = """
        You are a form schema generator. Convert the user's description into
        a valid JSON Schema for a form. Include:
        - Field names (camelCase)
        - Field types (string, number, boolean, array, object)
        - Validation rules (required, minLength, maxLength, pattern, etc.)
        - UI hints (placeholder, help text, field order)

        Output format:
        {
            "title": "Form Title",
            "description": "Form description",
            "type": "object",
            "properties": { ... },
            "required": [ ... ],
            "uiSchema": { ... }
        }
        """

        response = await self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )

        schema = json.loads(response)

        # Validate the generated schema
        if not self.schema_validator.validate(schema):
            raise InvalidSchemaError("Generated schema is invalid")

        return schema
```

### 1.3 Output Schema Format

```json
{
    "title": "Invoice Form",
    "description": "Create a new invoice",
    "type": "object",
    "properties": {
        "vendorName": {
            "type": "string",
            "title": "Vendor Name",
            "minLength": 1,
            "maxLength": 100
        },
        "amount": {
            "type": "number",
            "title": "Amount",
            "minimum": 0,
            "multipleOf": 0.01
        },
        "dueDate": {
            "type": "string",
            "format": "date",
            "title": "Due Date"
        },
        "lineItems": {
            "type": "array",
            "title": "Line Items",
            "items": {
                "type": "object",
                "properties": {
                    "description": { "type": "string" },
                    "quantity": { "type": "integer", "minimum": 1 },
                    "unitPrice": { "type": "number", "minimum": 0 }
                }
            }
        }
    },
    "required": ["vendorName", "amount", "dueDate"],
    "uiSchema": {
        "vendorName": {
            "ui:placeholder": "Enter vendor name",
            "ui:autofocus": true
        },
        "amount": {
            "ui:widget": "currency"
        },
        "dueDate": {
            "ui:widget": "date"
        },
        "lineItems": {
            "ui:options": {
                "addable": true,
                "removable": true
            }
        }
    }
}
```

---

## 2. Rendering Schemas into Reusable React Components

### 2.1 Component Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                  COMPONENT ARCHITECTURE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                    DynamicForm                           │   │
│   │   (Main container - receives schema, handles submit)     │   │
│   └─────────────────────────┬───────────────────────────────┘   │
│                             │                                    │
│              ┌──────────────┼──────────────┐                    │
│              │              │              │                    │
│              ▼              ▼              ▼                    │
│   ┌──────────────┐ ┌──────────────┐ ┌──────────────┐           │
│   │ FormField    │ │ FormField    │ │ FormField    │           │
│   │ (Wrapper)    │ │ (Wrapper)    │ │ (Wrapper)    │           │
│   └──────┬───────┘ └──────┬───────┘ └──────┬───────┘           │
│          │                │                │                    │
│          ▼                ▼                ▼                    │
│   ┌──────────────┐ ┌──────────────┐ ┌──────────────┐           │
│   │ TextInput    │ │ NumberInput  │ │ ArrayField   │           │
│   │ Component    │ │ Component    │ │ Component    │           │
│   └──────────────┘ └──────────────┘ └──────────────┘           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 React Implementation

```tsx
// DynamicForm.tsx
import React from 'react';
import { useForm, FormProvider } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { schemaToZod } from './schemaToZod';
import { FieldRenderer } from './FieldRenderer';

interface DynamicFormProps {
  schema: JSONSchema;
  uiSchema?: UISchema;
  onSubmit: (data: any) => void;
  initialValues?: Record<string, any>;
}

export const DynamicForm: React.FC<DynamicFormProps> = ({
  schema,
  uiSchema = {},
  onSubmit,
  initialValues = {}
}) => {
  // Convert JSON Schema to Zod for validation
  const zodSchema = schemaToZod(schema);

  const methods = useForm({
    resolver: zodResolver(zodSchema),
    defaultValues: initialValues
  });

  return (
    <FormProvider {...methods}>
      <form onSubmit={methods.handleSubmit(onSubmit)}>
        <h2>{schema.title}</h2>
        {schema.description && <p>{schema.description}</p>}

        {Object.entries(schema.properties || {}).map(([fieldName, fieldSchema]) => (
          <FieldRenderer
            key={fieldName}
            name={fieldName}
            schema={fieldSchema}
            uiSchema={uiSchema[fieldName]}
            required={schema.required?.includes(fieldName)}
          />
        ))}

        <button type="submit">Submit</button>
      </form>
    </FormProvider>
  );
};
```

```tsx
// FieldRenderer.tsx
import React from 'react';
import { TextInput, NumberInput, DateInput, ArrayField, ObjectField } from './fields';

interface FieldRendererProps {
  name: string;
  schema: FieldSchema;
  uiSchema?: UIFieldSchema;
  required?: boolean;
}

const fieldComponents = {
  string: TextInput,
  number: NumberInput,
  integer: NumberInput,
  boolean: CheckboxInput,
  array: ArrayField,
  object: ObjectField,
};

export const FieldRenderer: React.FC<FieldRendererProps> = ({
  name,
  schema,
  uiSchema = {},
  required
}) => {
  // Determine component based on type and format
  let Component = fieldComponents[schema.type] || TextInput;

  // Override with UI widget if specified
  if (uiSchema['ui:widget']) {
    Component = widgetRegistry[uiSchema['ui:widget']] || Component;
  }

  return (
    <div className="form-field">
      <label htmlFor={name}>
        {schema.title || name}
        {required && <span className="required">*</span>}
      </label>
      <Component
        name={name}
        schema={schema}
        uiSchema={uiSchema}
      />
      {schema.description && (
        <span className="help-text">{schema.description}</span>
      )}
    </div>
  );
};
```

---

## 3. Generating Validation Rules Dynamically

### 3.1 JSON Schema to Zod Converter

```typescript
// schemaToZod.ts
import { z, ZodSchema } from 'zod';

export function schemaToZod(jsonSchema: JSONSchema): ZodSchema {
  if (jsonSchema.type === 'object') {
    const shape: Record<string, ZodSchema> = {};

    for (const [key, propSchema] of Object.entries(jsonSchema.properties || {})) {
      let fieldSchema = convertField(propSchema);

      // Make optional if not in required array
      if (!jsonSchema.required?.includes(key)) {
        fieldSchema = fieldSchema.optional();
      }

      shape[key] = fieldSchema;
    }

    return z.object(shape);
  }

  return convertField(jsonSchema);
}

function convertField(schema: FieldSchema): ZodSchema {
  let zodSchema: ZodSchema;

  switch (schema.type) {
    case 'string':
      zodSchema = z.string();
      if (schema.minLength) zodSchema = zodSchema.min(schema.minLength);
      if (schema.maxLength) zodSchema = zodSchema.max(schema.maxLength);
      if (schema.pattern) zodSchema = zodSchema.regex(new RegExp(schema.pattern));
      if (schema.format === 'email') zodSchema = z.string().email();
      if (schema.format === 'date') zodSchema = z.string().date();
      break;

    case 'number':
    case 'integer':
      zodSchema = schema.type === 'integer' ? z.number().int() : z.number();
      if (schema.minimum !== undefined) zodSchema = zodSchema.min(schema.minimum);
      if (schema.maximum !== undefined) zodSchema = zodSchema.max(schema.maximum);
      break;

    case 'boolean':
      zodSchema = z.boolean();
      break;

    case 'array':
      const itemSchema = schema.items ? convertField(schema.items) : z.any();
      zodSchema = z.array(itemSchema);
      if (schema.minItems) zodSchema = zodSchema.min(schema.minItems);
      if (schema.maxItems) zodSchema = zodSchema.max(schema.maxItems);
      break;

    case 'object':
      zodSchema = schemaToZod(schema);
      break;

    default:
      zodSchema = z.any();
  }

  return zodSchema;
}
```

### 3.2 Custom Validation Rules

```typescript
// customValidators.ts
const customValidators = {
  currency: (value: number) => {
    return Number.isFinite(value) && value >= 0;
  },

  phoneNumber: (value: string) => {
    return /^\+?[\d\s-()]+$/.test(value);
  },

  futureDate: (value: string) => {
    return new Date(value) > new Date();
  },

  uniqueInArray: (array: any[], field: string) => {
    const values = array.map(item => item[field]);
    return new Set(values).size === values.length;
  }
};

// Integration with schema
function applyCustomValidators(schema: JSONSchema, zodSchema: ZodSchema): ZodSchema {
  if (schema['x-validators']) {
    for (const validatorName of schema['x-validators']) {
      const validator = customValidators[validatorName];
      if (validator) {
        zodSchema = zodSchema.refine(validator, {
          message: `Failed ${validatorName} validation`
        });
      }
    }
  }
  return zodSchema;
}
```

---

## 4. Enforcing Enterprise Standards

### 4.1 Security Standards

```typescript
// securityMiddleware.ts
class FormSecurityMiddleware {
  // Sanitize all string inputs
  sanitizeInput(value: string): string {
    // Remove potential XSS vectors
    return DOMPurify.sanitize(value, { ALLOWED_TAGS: [] });
  }

  // Validate file uploads
  validateFileUpload(file: File): boolean {
    const allowedTypes = ['image/jpeg', 'image/png', 'application/pdf'];
    const maxSize = 10 * 1024 * 1024; // 10MB

    return allowedTypes.includes(file.type) && file.size <= maxSize;
  }

  // Check for injection patterns
  detectInjection(value: string): boolean {
    const injectionPatterns = [
      /<script/i,
      /javascript:/i,
      /on\w+=/i,
      /data:/i
    ];

    return injectionPatterns.some(pattern => pattern.test(value));
  }

  // Apply to form submission
  processSubmission(formData: Record<string, any>): Record<string, any> {
    const processed: Record<string, any> = {};

    for (const [key, value] of Object.entries(formData)) {
      if (typeof value === 'string') {
        if (this.detectInjection(value)) {
          throw new SecurityError(`Potential injection detected in ${key}`);
        }
        processed[key] = this.sanitizeInput(value);
      } else {
        processed[key] = value;
      }
    }

    return processed;
  }
}
```

### 4.2 Consistency Standards

```typescript
// designSystem.ts
const DesignSystem = {
  // Field sizing
  fieldSizes: {
    small: 'w-24',
    medium: 'w-48',
    large: 'w-full'
  },

  // Label positioning
  labelPosition: 'top', // 'top' | 'left' | 'floating'

  // Error styling
  errorStyles: {
    border: 'border-red-500',
    text: 'text-red-600',
    background: 'bg-red-50'
  },

  // Required indicator
  requiredIndicator: '*',

  // Consistent spacing
  spacing: {
    fieldGap: 'mb-4',
    labelGap: 'mb-1',
    helpTextGap: 'mt-1'
  }
};

// Apply design system to rendered fields
function applyDesignSystem(schema: FieldSchema, uiSchema: UISchema) {
  return {
    className: `${DesignSystem.fieldSizes[uiSchema.size || 'medium']} ${DesignSystem.spacing.fieldGap}`,
    labelClassName: `${DesignSystem.spacing.labelGap}`,
    errorClassName: `${DesignSystem.errorStyles.text}`,
    // ... other styling
  };
}
```

### 4.3 Governance Standards

```typescript
// governanceRules.ts
interface GovernanceRule {
  id: string;
  description: string;
  check: (schema: JSONSchema) => GovernanceResult;
}

const governanceRules: GovernanceRule[] = [
  {
    id: 'GOV-001',
    description: 'All forms must have a title',
    check: (schema) => ({
      passed: !!schema.title,
      message: 'Form schema must include a title'
    })
  },
  {
    id: 'GOV-002',
    description: 'Sensitive fields must be marked',
    check: (schema) => {
      const sensitivePatterns = ['ssn', 'password', 'creditCard', 'bankAccount'];
      for (const [name, field] of Object.entries(schema.properties || {})) {
        if (sensitivePatterns.some(p => name.toLowerCase().includes(p))) {
          if (!field['x-sensitive']) {
            return {
              passed: false,
              message: `Field ${name} appears sensitive but is not marked as x-sensitive`
            };
          }
        }
      }
      return { passed: true };
    }
  },
  {
    id: 'GOV-003',
    description: 'Maximum fields per form',
    check: (schema) => ({
      passed: Object.keys(schema.properties || {}).length <= 30,
      message: 'Form exceeds maximum of 30 fields'
    })
  }
];

function validateGovernance(schema: JSONSchema): GovernanceReport {
  const results = governanceRules.map(rule => ({
    ruleId: rule.id,
    description: rule.description,
    ...rule.check(schema)
  }));

  return {
    passed: results.every(r => r.passed),
    results
  };
}
```

---

## 5. Complete System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    PROMPT-DRIVEN FORM BUILDER SYSTEM                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   User Input                                                                 │
│   "Create an employee onboarding form with..."                              │
│       │                                                                      │
│       ▼                                                                      │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        BACKEND                                       │   │
│   │                                                                      │   │
│   │   ┌────────────┐    ┌────────────┐    ┌────────────┐               │   │
│   │   │  Prompt    │───▶│    LLM     │───▶│  Schema    │               │   │
│   │   │  Parser    │    │  Service   │    │ Validator  │               │   │
│   │   └────────────┘    └────────────┘    └─────┬──────┘               │   │
│   │                                             │                       │   │
│   │   ┌─────────────────────────────────────────┼─────────────────┐    │   │
│   │   │                                         │                  │    │   │
│   │   │   ┌────────────┐    ┌────────────┐    │                   │    │   │
│   │   │   │ Governance │◀───│  Schema    │◀───┘                   │    │   │
│   │   │   │  Check     │    │  Store     │                        │    │   │
│   │   │   └────────────┘    └────────────┘                        │    │   │
│   │   │                                                            │    │   │
│   │   └────────────────────────────────────────────────────────────┘    │   │
│   │                                                                      │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│       │                                                                      │
│       ▼                                                                      │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        FRONTEND (React)                              │   │
│   │                                                                      │   │
│   │   ┌────────────┐    ┌────────────┐    ┌────────────┐               │   │
│   │   │  Schema    │───▶│  Dynamic   │───▶│   Form     │               │   │
│   │   │  Fetcher   │    │  Form      │    │  Renderer  │               │   │
│   │   └────────────┘    └────────────┘    └────────────┘               │   │
│   │                           │                   │                     │   │
│   │                           ▼                   ▼                     │   │
│   │                    ┌────────────┐     ┌────────────┐               │   │
│   │                    │ Validation │     │  Security  │               │   │
│   │                    │  (Zod)     │     │ Middleware │               │   │
│   │                    └────────────┘     └────────────┘               │   │
│   │                                                                      │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Summary

### Key Benefits

1. **Rapid Form Creation**: Natural language to working form in seconds
2. **Consistency**: Design system ensures uniform look and feel
3. **Validation**: Automatic rule generation from schema
4. **Security**: Built-in sanitization and injection prevention
5. **Governance**: Automated compliance checking
