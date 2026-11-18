# Design Tokens

Tokens in this document are sourced from the local variables in the [Get-A-Good-Job Figma file](https://www.figma.com/design/FHS6A7BBPkfR3QjF28iV8u/Get-A-Good-Job?node-id=1-15). The CSS custom properties live in [`frontend/src/styles/design-tokens.css`](frontend/src/styles/design-tokens.css). Element Plus adaptations are grouped in [`frontend/src/styles/element-plus/`](frontend/src/styles/element-plus/).

## Collections and modes

| Figma collection | Mode | Variables |
|---|---|---:|
| Colors | Default | 24 |
| 字体 | Mode 1 | 11 |

## Colors

### Primary

| Token | Value |
|---|---|
| `--color-primary-default` | `#2D62C7` |
| `--color-primary-selected` | `#2856AD` |
| `--color-primary-hover` | `#4270C7` |
| `--color-primary-disabled` | `#91B3F2` |

### Secondary

| Token | Value |
|---|---|
| `--color-secondary-default` | `#40ABED` |
| `--color-secondary-selected` | `#2881AD` |
| `--color-secondary-hover` | `#429AC7` |
| `--color-secondary-disabled` | `#91D2F2` |

### Feedback colors

| Group | Default | Selected | Hover | Disabled |
|---|---|---|---|---|
| Warning | `#E58A2E` | `#CC7014` | `#D9822B` | `#F2C291` |
| Red | `#E54252` | `#CC1427` | `#D92B3C` | `#F2919B` |
| Green | `#53B224` | `#3D990F` | `#48A61A` | `#9BD57E` |

### Text colors

| Token | Value |
|---|---|
| `--color-text-primary` | `#333740` |
| `--color-text-secondary` | `#484D59` |
| `--color-text-description` | `#667080` |
| `--color-text-disabled` | `#99A6BF` |

## Typography

The CSS token uses a common system font stack for web interfaces, with platform-native Chinese fonts as fallbacks. Figma style names Regular, Medium, SemiBold, and Bold map to CSS weights 400, 500, 600, and 700.

| Figma variable | CSS token | Value |
|---|---|---:|
| `size/caption` | `--font-size-caption` | 12px |
| `size/body-small` | `--font-size-body-small` | 13px |
| `size/body-large` | `--font-size-body-large` | 14px |
| `size/heading-small` | `--font-size-heading-small` | 15px |
| `size/heading-medium` | `--font-size-heading-medium` | 16px |
| `size/heading-large` | `--font-size-heading-large` | 20px |

## Usage

Import the token stylesheet once from the frontend entry point. Use the variables in component styles, for example:

```css
.button-primary {
  color: white;
  background: var(--color-primary-default);
  font-family: var(--font-family-default);
  font-size: var(--font-size-body-large);
  font-weight: var(--font-weight-medium);
}
```

The Figma file currently defines color and typography variables. Spacing, radius, shadow, and layout tokens are not included here because they are not present in those variable collections.

The application shell and Jobs page also define a small set of implementation tokens in `design-tokens.css` for the latest Figma composition. These cover the ambient background artwork, translucent surfaces, gradients, radii, layout anchors, and shadows; they are kept separate from the variables exported directly from Figma.

### Shell and Jobs composition tokens

| Token group | Examples |
|---|---|
| Surfaces | `--color-page-canvas`, `--color-page-panel`, `--color-sidebar-surface`, `--color-sidebar-active` |
| Backgrounds | `--background-framework-image`, `--gradient-query-action`, `--gradient-job-analysis` |
| Shadows | `--shadow-sidebar`, `--shadow-jobs-panel`, `--shadow-select`, `--shadow-model-select`, `--shadow-action` |
| Radii | `--radius-sidebar`, `--radius-jobs-panel`, `--radius-model-select`, `--radius-field` |
| Layout | `--layout-shell-padding`, `--layout-shell-gap`, `--layout-content-gap`, `--layout-header-height`, `--layout-sidebar-width` |

Use these semantic variables in the shared shell and Jobs page instead of repeating literal background and shadow values. The ambient Figma artwork is stored locally at `frontend/src/assets/figma/framework-background.svg`.

## Element Plus style library

`frontend/src/styles/element-plus/index.css` is the reusable theme entry point. It imports the design tokens and maps their colors and typography to Element Plus semantic CSS variables, then loads focused component styles by category:

| File | Responsibility |
|---|---|
| `theme.css` | Semantic Element Plus color and font mapping |
| `components/controls.css` | Buttons, links, inputs, selects, checkbox, radio, and check tags |
| `components/forms.css` | Form labels, required markers, validation messages, and field spacing |
| `components/data-display.css` | Cards, tables, tags, and data display states |
| `components/navigation.css` | Menus, tabs, and pagination |
| `components/feedback.css` | Alerts and loading indicators |
| `components/overlays.css` | Dialogs, poppers, dropdowns, and tooltips |

Import Element Plus' own stylesheet first, then import this entry point. This theme changes only properties backed by Figma tokens; dimensions, spacing, radius, shadows, and other properties without tokens retain Element Plus defaults. To reuse it in another Vue project, copy `design-tokens.css` and the `element-plus` directory together, then import `element-plus/index.css` after `element-plus/dist/index.css`.
