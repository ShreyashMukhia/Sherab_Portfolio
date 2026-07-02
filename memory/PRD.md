# Sherab Tamang — Football Portfolio

## Original problem statement
"Build me a portfolio for my brother who is a football player. Make a section for all his educations, a section for all the football institutes and clubs he has played in, a section for all his highlights, and a section for contact info."

## User choices
- Player: Sherab Tamang — Forward, No. 9
- Highlights: both videos + images
- Contact: display info AND working contact form (saves to MongoDB)
- Design: modern minimal, clean, lots of whitespace
- Assets: stock football imagery (placeholder), to be swapped later

## Architecture
- Frontend: React 19 + Tailwind + shadcn/ui + framer-motion + sonner + axios
- Backend: FastAPI + Motor (MongoDB) — all routes `/api` prefixed
- DB: MongoDB (`contact_messages`, `status_checks` collections)
- Deploy: GitHub → Vercel (frontend) — repo `ShreyashMukhia/Sherab_Portfolio`

## What's implemented (as of 2026-07-02)
- Navbar with smooth-scroll anchor nav (About, Education, Clubs, Highlights, Contact) + mobile menu
- Hero: name in large display type, position, tagline, action shot, stats bar (Appearances/Goals/Assists/Trophies)
- Education: vertical timeline of 3 items
- Clubs & Institutes: marquee strip + bento grid (Kickstart FC · Falcon FC · Darjeeling FA)
- Highlights: Tabs — Video Reel (HTML5 `<video>` from Pexels) + Photo Gallery (masonry)
- Contact: 
  - Display info (sherabtamang@gmail.com · +91 8250994365 · Karnataka, India)
  - Social links (Instagram / Transfermarkt / LinkedIn — placeholders)
  - Working form → `POST /api/contact` → MongoDB
- Footer with player name + copyright
- Backend endpoints: `GET /api/`, `POST /api/status`, `GET /api/status`, `POST /api/contact`, `GET /api/contact`
- Vercel deploy fix: `frontend/.npmrc` with `legacy-peer-deps=true`

## Backlog (P1 / P2)
- P1: replace stock imagery with real photos of Sherab
- P1: replace Pexels sample videos with real highlights (YouTube embed or MP4)
- P1: update social links with real profiles
- P2: admin route to view contact-form submissions in-browser
- P2: email delivery of contact-form submissions (Resend / SendGrid integration)
- P2: SEO metadata + Open Graph card
- P2: real club logos (Kickstart FC / Falcon FC / Darjeeling FA badges)
