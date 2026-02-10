# AI Business Automation Agent SaaS

A production-ready AI-powered business automation platform that handles emails, generates invoices, manages CRM, and sends weekly reports with minimal human input.

## Features

- **AI Email Processing**: Reads and intelligently replies to business emails
- **Invoice Generation**: Creates and sends professional PDF invoices
- **CRM System**: Tracks leads and customers
- **Weekly Reports**: Automated business analytics reports
- **Multi-LLM Support**: Works with OpenAI, Anthropic, and Local LLMs (LM Studio, Ollama)
- **Stripe Billing**: Built-in subscription management

## Tech Stack

### Backend
- Python 3.11 + FastAPI
- PostgreSQL + SQLAlchemy
- Redis for caching and queues
- ChromaDB for vector memory
- ReportLab for PDF generation

### Frontend
- React 18 + TypeScript
- Tailwind CSS + shadcn/ui
- Zustand for state management
- Recharts for data visualization

## Quick Start

### Prerequisites
- Docker & Docker Compose
- (Optional) Stripe account for billing
- (Optional) OpenAI/Anthropic API key

### 1. Clone and Configure

```bash
git clone <repository>
cd ai-automation-saas

# Copy environment file
cp backend/.env.example backend/.env

# Edit .env with your settings
nano backend/.env
```

### 2. Run with Docker

```bash
cd docker
docker-compose up -d
```

This will start:
- Frontend at http://localhost
- Backend API at http://localhost:8000
- PostgreSQL at localhost:5432
- Redis at localhost:6379

### 3. Create First User

```bash
# Access backend container
docker exec -it ai-automation-backend bash

# Run Python to create user
python -c "
from app.db.database import SessionLocal
from app.models.models import User
from app.core.security import get_password_hash
from app.models.models import UserSettings

db = SessionLocal()
user = User(
    email='admin@example.com',
    hashed_password=get_password_hash('password'),
    full_name='Admin User'
)
db.add(user)
db.commit()
db.refresh(user)
settings = UserSettings(user_id=user.id)
db.add(settings)
db.commit()
print('User created!')
"
```

## Development Setup

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

## Configuration

### LLM Providers

The system supports multiple LLM providers with automatic fallback:

1. **OpenAI** (recommended): Set `OPENAI_API_KEY`
2. **Anthropic Claude**: Set `ANTHROPIC_API_KEY`
3. **Local LLM** (LM Studio/Ollama): Set `LOCAL_LLM_URL`

Configure in Settings > AI Configuration or via environment variables.

### Email Integration

For Gmail:
1. Enable 2FA on your Google account
2. Generate an App Password at https://myaccount.google.com/apppasswords
3. Use the App Password (not your regular password) in settings

### Stripe Billing

1. Create a Stripe account
2. Set up products and prices in Stripe Dashboard
3. Add price IDs to your `.env`:
   - `STRIPE_BASIC_PRICE_ID`
   - `STRIPE_PRO_PRICE_ID`
   - `STRIPE_AUTOMATION_PRICE_ID`
4. Set webhook endpoint to `https://yourdomain.com/api/billing/webhook`

## Deployment

### VPS Deployment (Ubuntu)

1. **Provision server** with Docker installed

2. **Clone repository**:
```bash
git clone <repository>
cd ai-automation-saas
```

3. **Create environment file**:
```bash
nano backend/.env
```

4. **Start services**:
```bash
cd docker
docker-compose up -d
```

5. **Setup reverse proxy** (nginx):
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:80;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### SSL with Let's Encrypt

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

## Pricing Tiers

| Tier | Price | Features |
|------|-------|----------|
| Free | £0 | 14-day trial, 50 emails/month |
| Basic | £15/mo | 200 emails, 20 invoices, weekly reports |
| Pro | £29/mo | Unlimited emails & invoices, daily reports |
| Automation+ | £49/mo | Full automation, API access, custom training |

## API Documentation

Once running, access API docs at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   React     │────▶│   FastAPI   │────▶│  PostgreSQL │
│  Frontend   │◀────│   Backend   │◀────│    (Data)   │
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
                    ┌──────┴──────┐
                    │             │
              ┌─────▼─────┐  ┌────▼────┐
              │   Redis   │  │ ChromaDB│
              │  (Cache)  │  │(Memory) │
              └───────────┘  └─────────┘
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

MIT License - see LICENSE file for details

## Support

For issues and feature requests, please use GitHub Issues.

---

Built with ❤️ for small business automation.
