# Task 11: Generating a Frontend Project from a Figma Design Using AI

## Question

Our organization wants to generate frontend code automatically using AI based on a Figma design file. Explain how you would design this system: extract design tokens and components from Figma, structure prompts for AI-based code generation, define folder and component architecture, and ensure developer ownership, code quality, and security.

---

## 1. Extracting Design Tokens and Components from Figma

### 1.1 Figma API Integration Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│              FIGMA EXTRACTION PIPELINE                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────┐                                           │
│   │   Figma File    │  Design source                            │
│   │   (URL/ID)      │                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │   Figma API     │  GET /files/:file_key                     │
│   │   Connector     │  GET /files/:file_key/nodes               │
│   └────────┬────────┘                                           │
│            │                                                     │
│   ┌────────┴────────────────────────────────────────┐           │
│   │                                                  │           │
│   ▼                                                  ▼           │
│   ┌─────────────────┐                    ┌─────────────────┐    │
│   │  Design Tokens  │                    │   Components    │    │
│   │   Extractor     │                    │   Extractor     │    │
│   └────────┬────────┘                    └────────┬────────┘    │
│            │                                      │              │
│            ▼                                      ▼              │
│   ┌─────────────────┐                    ┌─────────────────┐    │
│   │   Colors        │                    │   Button        │    │
│   │   Typography    │                    │   Card          │    │
│   │   Spacing       │                    │   Input         │    │
│   │   Shadows       │                    │   Modal         │    │
│   │   Border Radius │                    │   ...           │    │
│   └─────────────────┘                    └─────────────────┘    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Design Token Extraction

```python
class FigmaTokenExtractor:
    def __init__(self, access_token: str):
        self.api = FigmaAPI(access_token)

    def extract_tokens(self, file_key: str) -> DesignTokens:
        """
        Extract design tokens from Figma file
        """
        file_data = self.api.get_file(file_key)

        return DesignTokens(
            colors=self.extract_colors(file_data),
            typography=self.extract_typography(file_data),
            spacing=self.extract_spacing(file_data),
            shadows=self.extract_shadows(file_data),
            borderRadius=self.extract_border_radius(file_data)
        )

    def extract_colors(self, file_data: dict) -> dict:
        """
        Extract color styles from Figma
        """
        colors = {}
        styles = file_data.get('styles', {})

        for style_id, style_info in styles.items():
            if style_info.get('styleType') == 'FILL':
                node = self.api.get_style_node(style_id)
                fills = node.get('fills', [])
                if fills and fills[0].get('type') == 'SOLID':
                    color = fills[0].get('color', {})
                    colors[style_info['name']] = {
                        'hex': self.rgb_to_hex(color),
                        'rgb': f"rgb({color['r']*255}, {color['g']*255}, {color['b']*255})",
                        'opacity': fills[0].get('opacity', 1)
                    }

        return colors

    def extract_typography(self, file_data: dict) -> dict:
        """
        Extract text styles from Figma
        """
        typography = {}
        styles = file_data.get('styles', {})

        for style_id, style_info in styles.items():
            if style_info.get('styleType') == 'TEXT':
                node = self.api.get_style_node(style_id)
                style = node.get('style', {})
                typography[style_info['name']] = {
                    'fontFamily': style.get('fontFamily'),
                    'fontSize': style.get('fontSize'),
                    'fontWeight': style.get('fontWeight'),
                    'lineHeight': style.get('lineHeightPx'),
                    'letterSpacing': style.get('letterSpacing')
                }

        return typography
```

### 1.3 Component Extraction

```python
class FigmaComponentExtractor:
    def extract_components(self, file_key: str) -> List[ComponentDefinition]:
        """
        Extract component definitions from Figma
        """
        file_data = self.api.get_file(file_key)
        components = []

        for node in self.traverse_nodes(file_data['document']):
            if node.get('type') == 'COMPONENT':
                components.append(self.parse_component(node))

        return components

    def parse_component(self, node: dict) -> ComponentDefinition:
        """
        Parse a Figma component node into structured definition
        """
        return ComponentDefinition(
            name=node['name'],
            figma_id=node['id'],
            type=self.infer_component_type(node),
            variants=self.extract_variants(node),
            properties=self.extract_properties(node),
            children=self.extract_children(node),
            styles={
                'width': node.get('absoluteBoundingBox', {}).get('width'),
                'height': node.get('absoluteBoundingBox', {}).get('height'),
                'layout': self.extract_layout(node),
                'fills': node.get('fills', []),
                'strokes': node.get('strokes', []),
                'effects': node.get('effects', [])
            }
        )

    def infer_component_type(self, node: dict) -> str:
        """
        Infer the semantic type of a component
        """
        name_lower = node['name'].lower()

        type_mapping = {
            'button': ['button', 'btn', 'cta'],
            'input': ['input', 'textfield', 'text field'],
            'card': ['card'],
            'modal': ['modal', 'dialog', 'popup'],
            'header': ['header', 'navbar', 'navigation'],
            'footer': ['footer'],
            'table': ['table', 'grid'],
            'list': ['list', 'menu']
        }

        for component_type, keywords in type_mapping.items():
            if any(kw in name_lower for kw in keywords):
                return component_type

        return 'generic'
```

---

## 2. Structuring Prompts for AI-Based Code Generation

### 2.1 Prompt Engineering Strategy

```python
class CodeGenerationPromptBuilder:
    def build_component_prompt(
        self,
        component: ComponentDefinition,
        design_tokens: DesignTokens,
        framework: str = "react"
    ) -> str:
        """
        Build a structured prompt for AI code generation
        """
        prompt = f"""
Generate a {framework.upper()} component based on the following Figma design specification.

## Component Name
{component.name}

## Component Type
{component.type}

## Design Specifications

### Dimensions
- Width: {component.styles['width']}px
- Height: {component.styles['height']}px

### Layout
{json.dumps(component.styles['layout'], indent=2)}

### Variants
{self.format_variants(component.variants)}

### Child Elements
{self.format_children(component.children)}

## Design Tokens (Use These)
### Colors
{json.dumps(design_tokens.colors, indent=2)}

### Typography
{json.dumps(design_tokens.typography, indent=2)}

## Requirements
1. Use TypeScript with proper type definitions
2. Use Tailwind CSS for styling (reference design tokens)
3. Make the component accessible (ARIA labels, keyboard navigation)
4. Include JSDoc comments
5. Export as default and named export

## Output Format
Provide the complete component code including:
1. Component file (ComponentName.tsx)
2. Types file (ComponentName.types.ts)
3. Storybook story (ComponentName.stories.tsx)
4. Unit test file (ComponentName.test.tsx)
"""
        return prompt

    def format_variants(self, variants: List[Variant]) -> str:
        """Format component variants for the prompt"""
        if not variants:
            return "No variants"

        lines = []
        for variant in variants:
            lines.append(f"- {variant.name}: {variant.description}")
            for prop, values in variant.properties.items():
                lines.append(f"  - {prop}: {', '.join(values)}")

        return "\n".join(lines)
```

### 2.2 Multi-Stage Generation

```
┌─────────────────────────────────────────────────────────────────┐
│              MULTI-STAGE CODE GENERATION                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Stage 1: Structure Generation                                  │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │ Input: Component definition                              │   │
│   │ Output: Component structure (props, state, handlers)     │   │
│   └─────────────────────────────────────────────────────────┘   │
│                         │                                        │
│                         ▼                                        │
│   Stage 2: Style Generation                                      │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │ Input: Structure + Design tokens                         │   │
│   │ Output: Tailwind classes / CSS modules                   │   │
│   └─────────────────────────────────────────────────────────┘   │
│                         │                                        │
│                         ▼                                        │
│   Stage 3: Logic Generation                                      │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │ Input: Structure + Behavior specs                        │   │
│   │ Output: Event handlers, state management                 │   │
│   └─────────────────────────────────────────────────────────┘   │
│                         │                                        │
│                         ▼                                        │
│   Stage 4: Test Generation                                       │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │ Input: Component code                                    │   │
│   │ Output: Unit tests, Storybook stories                    │   │
│   └─────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Folder and Component Architecture

### 3.1 Generated Project Structure

```
generated-project/
├── src/
│   ├── components/
│   │   ├── atoms/                    # Basic building blocks
│   │   │   ├── Button/
│   │   │   │   ├── Button.tsx
│   │   │   │   ├── Button.types.ts
│   │   │   │   ├── Button.styles.ts
│   │   │   │   ├── Button.test.tsx
│   │   │   │   ├── Button.stories.tsx
│   │   │   │   └── index.ts
│   │   │   ├── Input/
│   │   │   ├── Icon/
│   │   │   └── Typography/
│   │   │
│   │   ├── molecules/                # Combinations of atoms
│   │   │   ├── SearchBar/
│   │   │   ├── FormField/
│   │   │   └── Card/
│   │   │
│   │   ├── organisms/                # Complex components
│   │   │   ├── Header/
│   │   │   ├── Footer/
│   │   │   └── DataTable/
│   │   │
│   │   └── templates/                # Page layouts
│   │       ├── DashboardLayout/
│   │       └── AuthLayout/
│   │
│   ├── design-system/
│   │   ├── tokens/
│   │   │   ├── colors.ts
│   │   │   ├── typography.ts
│   │   │   ├── spacing.ts
│   │   │   └── index.ts
│   │   ├── theme.ts
│   │   └── tailwind.config.js
│   │
│   ├── hooks/
│   │   └── useDesignTokens.ts
│   │
│   └── utils/
│       └── classNames.ts
│
├── .storybook/
├── tests/
├── package.json
├── tsconfig.json
├── tailwind.config.js
└── README.md
```

### 3.2 Component Template

```typescript
// Button/Button.tsx
import React from 'react';
import { ButtonProps } from './Button.types';
import { buttonStyles } from './Button.styles';
import { cn } from '@/utils/classNames';

/**
 * Primary button component
 *
 * @figma https://figma.com/file/xxx/Button
 * @generated This file was auto-generated from Figma
 * @owner frontend-team
 */
export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'medium',
  disabled = false,
  loading = false,
  children,
  onClick,
  ...props
}) => {
  return (
    <button
      className={cn(
        buttonStyles.base,
        buttonStyles.variants[variant],
        buttonStyles.sizes[size],
        disabled && buttonStyles.disabled,
        loading && buttonStyles.loading
      )}
      disabled={disabled || loading}
      onClick={onClick}
      {...props}
    >
      {loading && <Spinner size="small" />}
      {children}
    </button>
  );
};

export default Button;
```

---

## 4. Ensuring Developer Ownership, Code Quality, and Security

### 4.1 Developer Ownership

```yaml
# .github/CODEOWNERS
# Generated components require review from frontend team

/src/components/atoms/    @frontend-team @design-system-team
/src/components/molecules/ @frontend-team
/src/components/organisms/ @frontend-team @tech-lead
/src/design-system/       @design-system-team

# Security-sensitive components
/src/components/**/Auth*  @security-team @frontend-team
```

### 4.2 Code Quality Checks

```typescript
// quality-checks.ts
interface QualityCheckResult {
  passed: boolean;
  score: number;
  issues: Issue[];
}

const qualityChecks = {
  // Accessibility check
  async checkAccessibility(code: string): Promise<QualityCheckResult> {
    const issues = [];

    // Check for ARIA labels
    if (!code.includes('aria-label') && !code.includes('aria-labelledby')) {
      issues.push({
        severity: 'warning',
        message: 'Missing ARIA labels'
      });
    }

    // Check for keyboard handlers
    if (code.includes('onClick') && !code.includes('onKeyDown')) {
      issues.push({
        severity: 'warning',
        message: 'Missing keyboard handler for click event'
      });
    }

    return {
      passed: issues.filter(i => i.severity === 'error').length === 0,
      score: 1 - (issues.length * 0.1),
      issues
    };
  },

  // TypeScript check
  async checkTypeScript(code: string): Promise<QualityCheckResult> {
    // Run tsc --noEmit
    const result = await runTypeScriptCompiler(code);
    return {
      passed: result.errors.length === 0,
      score: result.errors.length === 0 ? 1 : 0,
      issues: result.errors.map(e => ({ severity: 'error', message: e }))
    };
  },

  // ESLint check
  async checkLinting(code: string): Promise<QualityCheckResult> {
    const result = await runESLint(code);
    return {
      passed: result.errorCount === 0,
      score: 1 - (result.errorCount * 0.1 + result.warningCount * 0.05),
      issues: result.messages
    };
  },

  // Security check
  async checkSecurity(code: string): Promise<QualityCheckResult> {
    const issues = [];

    // Check for dangerous patterns
    const dangerousPatterns = [
      { pattern: /dangerouslySetInnerHTML/g, message: 'Use of dangerouslySetInnerHTML' },
      { pattern: /eval\(/g, message: 'Use of eval()' },
      { pattern: /innerHTML\s*=/g, message: 'Direct innerHTML assignment' }
    ];

    for (const { pattern, message } of dangerousPatterns) {
      if (pattern.test(code)) {
        issues.push({ severity: 'error', message });
      }
    }

    return {
      passed: issues.length === 0,
      score: issues.length === 0 ? 1 : 0,
      issues
    };
  }
};
```

### 4.3 Security Measures

```typescript
// security-sanitizer.ts
class CodeSecuritySanitizer {
  /**
   * Sanitize generated code before saving
   */
  sanitize(code: string): string {
    let sanitized = code;

    // Remove any hardcoded credentials
    sanitized = this.removeCredentials(sanitized);

    // Escape user-facing strings
    sanitized = this.escapeStrings(sanitized);

    // Add security headers to fetch calls
    sanitized = this.secureNetworkCalls(sanitized);

    return sanitized;
  }

  private removeCredentials(code: string): string {
    // Remove API keys, tokens, etc.
    const patterns = [
      /api[_-]?key\s*[:=]\s*['"][^'"]+['"]/gi,
      /token\s*[:=]\s*['"][^'"]+['"]/gi,
      /password\s*[:=]\s*['"][^'"]+['"]/gi
    ];

    for (const pattern of patterns) {
      code = code.replace(pattern, 'API_KEY_REMOVED');
    }

    return code;
  }

  private escapeStrings(code: string): string {
    // Ensure user-facing strings are properly escaped
    // This is handled at runtime, but we add a check
    return code;
  }

  private secureNetworkCalls(code: string): string {
    // Add CSRF tokens, secure headers to fetch calls
    return code.replace(
      /fetch\(([^,)]+)\)/g,
      'fetch($1, { credentials: "same-origin" })'
    );
  }
}
```

### 4.4 Review Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│              GENERATED CODE REVIEW WORKFLOW                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────┐                                           │
│   │ AI Generates    │                                           │
│   │ Code            │                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Automated       │  ESLint, TypeScript, Security checks      │
│   │ Quality Checks  │                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│       ┌────┴────┐                                               │
│       │         │                                                │
│    Pass      Fail ───▶ Regenerate with feedback                 │
│       │                                                          │
│       ▼                                                          │
│   ┌─────────────────┐                                           │
│   │ Create PR       │  Auto-generated PR with:                  │
│   │                 │  - Code changes                            │
│   │                 │  - Figma link                              │
│   │                 │  - Quality report                          │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Human Review    │  Required reviewers:                      │
│   │                 │  - Frontend developer                      │
│   │                 │  - Design system owner                     │
│   └────────┬────────┘                                           │
│            │                                                     │
│       ┌────┴────┐                                               │
│       │         │                                                │
│   Approve    Request Changes                                     │
│       │         │                                                │
│       ▼         ▼                                                │
│   ┌─────────┐ ┌─────────────┐                                   │
│   │ Merge   │ │ Developer   │                                   │
│   │ to Main │ │ Modifies    │                                   │
│   └─────────┘ └─────────────┘                                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Summary

### Key Principles

1. **Design Token Extraction**: Systematic extraction of colors, typography, spacing from Figma
2. **Structured Prompts**: Multi-stage, context-rich prompts for consistent code generation
3. **Atomic Design**: Organize components following atomic design principles
4. **Quality Gates**: Automated checks for accessibility, security, and code quality
5. **Human Oversight**: All generated code requires human review before merge
6. **Clear Ownership**: CODEOWNERS file defines who is responsible for each component
