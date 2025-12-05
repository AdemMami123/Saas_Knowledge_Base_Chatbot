# Frontend README

This is the Next.js frontend for the SaaS Chatbot application.

## Tech Stack

- **Next.js 14+** with App Router
- **TypeScript** for type safety
- **Tailwind CSS** for styling
- **shadcn/ui** component library (to be installed)
- **NextAuth.js** for authentication (Sprint 1)
- **React Query** for server state management (Sprint 1)
- **Zustand** for client state management

## Getting Started

1. Install dependencies:
   ```bash
   pnpm install
   ```

2. Copy environment variables:
   ```bash
   cp ../.env.example .env.local
   ```

3. Run development server:
   ```bash
   pnpm dev
   ```

4. Open [http://localhost:3000](http://localhost:3000)

## Project Structure

```
frontend/
├── app/                    # Next.js App Router
│   ├── (auth)/            # Auth pages (sign-in, sign-up)
│   ├── dashboard/         # Dashboard pages
│   │   ├── documents/    # Document management
│   │   ├── chat/         # Chat interface
│   │   ├── settings/     # Workspace settings
│   │   └── billing/      # Billing & subscription
│   ├── layout.tsx        # Root layout
│   ├── page.tsx          # Landing page
│   └── globals.css       # Global styles
├── components/            # React components
│   ├── ui/               # Generic UI components
│   ├── chat/             # Chat-specific components
│   ├── documents/        # Document-specific components
│   └── layout/           # Layout components
└── lib/                   # Utilities
    ├── api-client.ts     # API client wrapper
    └── config.ts         # App configuration
```

## Development Guidelines

- Use TypeScript for all new files
- Follow the existing folder structure
- Use Tailwind CSS for styling
- Keep components small and focused
- Write tests for critical functionality (Sprint 3+)

## Sprint Progress

- ✅ Sprint 0: Project structure setup
- ⏳ Sprint 1: Authentication & multi-tenancy
- ⏳ Sprint 2: Document upload
- ⏳ Sprint 3: RAG & chat interface
- ⏳ Sprint 4: Workspace management
- ⏳ Sprint 5: Billing integration
