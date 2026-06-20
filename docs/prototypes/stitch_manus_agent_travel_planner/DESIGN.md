---
name: Multi-Agent Intelligence
colors:
  surface: '#f8f9ff'
  surface-dim: '#cbdbf5'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eff4ff'
  surface-container: '#e5eeff'
  surface-container-high: '#dce9ff'
  surface-container-highest: '#d3e4fe'
  on-surface: '#0b1c30'
  on-surface-variant: '#424754'
  inverse-surface: '#213145'
  inverse-on-surface: '#eaf1ff'
  outline: '#727785'
  outline-variant: '#c2c6d6'
  surface-tint: '#005ac2'
  primary: '#0058be'
  on-primary: '#ffffff'
  primary-container: '#2170e4'
  on-primary-container: '#fefcff'
  inverse-primary: '#adc6ff'
  secondary: '#006c49'
  on-secondary: '#ffffff'
  secondary-container: '#6cf8bb'
  on-secondary-container: '#00714d'
  tertiary: '#924700'
  on-tertiary: '#ffffff'
  tertiary-container: '#b75b00'
  on-tertiary-container: '#fffbff'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#d8e2ff'
  primary-fixed-dim: '#adc6ff'
  on-primary-fixed: '#001a42'
  on-primary-fixed-variant: '#004395'
  secondary-fixed: '#6ffbbe'
  secondary-fixed-dim: '#4edea3'
  on-secondary-fixed: '#002113'
  on-secondary-fixed-variant: '#005236'
  tertiary-fixed: '#ffdcc6'
  tertiary-fixed-dim: '#ffb786'
  on-tertiary-fixed: '#311400'
  on-tertiary-fixed-variant: '#723600'
  background: '#f8f9ff'
  on-background: '#0b1c30'
  surface-variant: '#d3e4fe'
typography:
  display:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  headline-md:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.01em
  code-sm:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 20px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  page_margin: 24px
  card_padding: 20px
  gutter: 16px
  stack_sm: 8px
  stack_md: 12px
---

## Brand & Style
The design system focuses on the collaborative intelligence of a multi-agent travel planning environment. It conveys technical precision and reliability through a clean, systematic interface. The style is **Corporate / Modern**, emphasizing the distinction between different agent roles—the strategic Planner and the tactical Executor. 

The UI evokes a sense of orchestrated efficiency, where complex backend logic is presented through a structured, easy-to-follow narrative. It uses a high-contrast background-to-surface relationship to ensure that active agent processes remain the focal point of the user experience.

## Colors
The palette is functionally driven to distinguish between agent personas. **Primary Blue (#3B82F6)** is reserved for the Planner agent and strategic navigation elements. **Secondary Green (#10B981)** identifies the Executor agent and action-oriented tasks. 

The background hierarchy uses a cool gray base (**#F3F4F6**) to lift white surfaces (**#FFFFFF**), creating a clear workspace for itinerary data. Success states utilize a bright green to signal completed graph nodes, while a neutral slate gray handles secondary metadata and UI borders.

## Typography
The system utilizes **Inter** for all UI elements to ensure maximum legibility and a modern, neutral tone. Text hierarchy is established through weight and color (using Primary/Secondary colors for Agent-specific labels). 

**JetBrains Mono** is employed for technical logs, API responses, and graph execution details to reflect the underlying LangGraph architecture. For mobile views, large display headings should scale down to 24px (headline-lg) to maintain layout integrity within narrow containers.

## Layout & Spacing
The layout follows a **Fixed-Fluid hybrid grid**. The main content area uses a 12-column grid system for desktop, transitioning to a single-column stack on mobile. 

Consistency is maintained through a strict 24px outer page margin and 20px internal card padding. The spacing rhythm favors a "stacked" approach for the LangGraph workflow, where vertical gaps between agent thoughts or actions are kept at 12px to visualize the sequential nature of the travel planning process.

## Elevation & Depth
Depth is created through **Tonal Layers** rather than heavy shadows. Since the background is a soft gray, card elements rely on a subtle 1px border (#E5E7EB) to define their boundaries. 

For interactive or "active" agent steps, use a low-opacity ambient shadow (Blur: 8px, Y: 4px, Color: rgba(0,0,0,0.05)) to suggest focus. This approach keeps the interface feeling lightweight and fast, mirroring the performance of the AI agents.

## Shapes
The shape language is structured yet approachable. **Cards** use a 12px radius to soften the technical data they contain. **Input fields and Buttons** follow an 8px radius for a crisp, functional appearance. Small UI elements like **Status Badges** and Agent tags use a tighter 6px radius to distinguish them from primary interaction points.

## Components

- **Buttons:** Use solid fills with the Primary (Planner) or Secondary (Executor) colors. Text should be white, 14px SemiBold.
- **Agent Cards:** Feature a top border or a small side-indicator in the respective Agent's color to instantly communicate which AI is currently processing. 
- **Badges/Chips:** Use light tinted backgrounds with high-contrast text (e.g., Light Blue bg with Dark Blue text for "Planning" status).
- **Execution Logs:** Containers using a dark or very light gray background with JetBrains Mono text to distinguish between the "User Interface" and the "Agent Logic."
- **Input Fields:** 8px rounded borders, #E5E7EB border color, switching to Primary Blue on focus.
- **Itinerary Timeline:** A vertical line component connecting cards to represent the LangGraph path, using #E5E7EB with Success Green dots for completed steps.