# Project Contracts

## Git Branch Structure

```
main (stable and ready for delivery)

├── feature/feature-name

├── bug/bug-name

└── refactor/refactor-name
```

### Rules

- main: Main development branch due to project simplicity. All features go here first.

- feature/* : For new features. Created from main.

- bug/* : For bug fixes. Created from main.

- refactor/* : For code restructuring without changing functionality. Created from main.

- Each branch should ideally be handled by one person.

### Workflow

1. Create branch from main

2. Make changes and commit

3. Code review

4. Merge with main after approval

---

## Commit Messages

### Format

```
<type> : <short description>
```
  
### Commit Types

- feat: New feature

- fix: Bug fix

- docs: Documentation changes

- style: Code style changes (formatting, etc)

- refactor: Code rewrite without changing functionality

- test: Adding or modifying tests

- chore: Changes related to tools, dependencies, and project setup (not main code)

### Rules

- Commits should be short enough to include only one type

- Use imperative mood ("add" not "added")

- Short and precise description (max 50 characters)

- No period at the end

---

## Code Style

### Backend (Python/Django)

- snake_case for variables and functions

- PascalCase for classes

- UPPER_CASE for constants

- Follow PEP 8

- Use type hints

### Frontend (React/Next.js)

- camelCase for variables and functions

- PascalCase for components

- Use ESLint and Prettier

- Follow Airbnb JavaScript Style Guide

---

## Naming Conventions

### APIs

- Use kebab-case: /api/cases/open-cases/

- Use plural nouns: /cases/ not /case/

- Logical nesting: /cases/123/evidence/

### Models

- Model names: singular, PascalCase (CriminalCase, Evidence)

- Table names: plural, snake_case (criminal_cases, evidences)

- Fields: snake_case (created_at, national_id)