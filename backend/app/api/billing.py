from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.auth import get_current_active_user
from app.models.models import User, SubscriptionTier
from app.models.schemas import (
    CreateCheckoutSessionRequest,
    CreateCheckoutSessionResponse,
    SubscriptionData
)
from app.services.stripe_service import StripeService

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/subscription", response_model=SubscriptionData)
def get_subscription(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current subscription details"""
    stripe_service = StripeService()
    
    subscription_data = {
        "tier": current_user.subscription_tier,
        "status": "active" if current_user.subscription_tier != SubscriptionTier.FREE else "inactive"
    }
    
    # Get Stripe subscription details if exists
    if current_user.stripe_subscription_id:
        sub = stripe_service.get_subscription(current_user.stripe_subscription_id)
        if sub:
            subscription_data["status"] = sub["status"]
            subscription_data["current_period_end"] = sub["current_period_end"]
            subscription_data["cancel_at_period_end"] = sub["cancel_at_period_end"]
    
    return subscription_data


@router.post("/checkout-session", response_model=CreateCheckoutSessionResponse)
def create_checkout_session(
    request: CreateCheckoutSessionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create Stripe checkout session for subscription"""
    stripe_service = StripeService()
    
    # Map price ID to tier
    tier_map = {
        stripe_service.price_ids[SubscriptionTier.BASIC]: SubscriptionTier.BASIC,
        stripe_service.price_ids[SubscriptionTier.PRO]: SubscriptionTier.PRO,
        stripe_service.price_ids[SubscriptionTier.AUTOMATION]: SubscriptionTier.AUTOMATION
    }
    
    tier = tier_map.get(request.price_id)
    if not tier:
        raise HTTPException(status_code=400, detail="Invalid price ID")
    
    try:
        session = stripe_service.create_checkout_session(current_user, tier)
        return CreateCheckoutSessionResponse(**session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/portal-session")
def create_portal_session(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create Stripe customer portal session"""
    if not current_user.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No subscription found")
    
    stripe_service = StripeService()
    
    try:
        url = stripe_service.create_portal_session(current_user)
        return {"url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """Handle Stripe webhook events"""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing signature header")
    
    stripe_service = StripeService()
    
    try:
        result = stripe_service.handle_webhook(payload, sig_header)
        
        if result.get("handled") and result.get("user_id"):
            user = db.query(User).filter(User.id == result["user_id"]).first()
            
            if user:
                if result["event_type"] == "checkout.session.completed":
                    # Update user subscription
                    tier = result.get("tier")
                    if tier:
                        user.subscription_tier = SubscriptionTier(tier)
                        user.stripe_subscription_id = result.get("subscription_id")
                    db.commit()
                    
                elif result["event_type"] == "customer.subscription.deleted":
                    # Downgrade to free
                    user.subscription_tier = SubscriptionTier.FREE
                    user.stripe_subscription_id = None
                    db.commit()
        
        return {"status": "success"}
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pricing")
def get_pricing():
    """Get pricing information"""
    stripe_service = StripeService()
    
    return {
        "plans": [
            {
                "tier": "free",
                "name": "Free Trial",
                "price": 0,
                "description": "14-day free trial",
                "features": [
                    "50 emails/month",
                    "Basic AI replies",
                    "5 invoices/month",
                    "Basic CRM"
                ]
            },
            {
                "tier": "basic",
                "name": "Basic",
                "price": 15,
                "price_id": stripe_service.price_ids.get(SubscriptionTier.BASIC),
                "description": "For freelancers and solopreneurs",
                "features": [
                    "200 emails/month",
                    "Smart AI replies",
                    "20 invoices/month",
                    "Full CRM",
                    "Weekly reports"
                ]
            },
            {
                "tier": "pro",
                "name": "Pro",
                "price": 29,
                "price_id": stripe_service.price_ids.get(SubscriptionTier.PRO),
                "description": "For growing businesses",
                "features": [
                    "Unlimited emails",
                    "Advanced AI with memory",
                    "Unlimited invoices",
                    "Advanced CRM",
                    "Daily reports",
                    "Priority support"
                ]
            },
            {
                "tier": "automation",
                "name": "Automation+",
                "price": 49,
                "price_id": stripe_service.price_ids.get(SubscriptionTier.AUTOMATION),
                "description": "Full automation suite",
                "features": [
                    "Everything in Pro",
                    "Full automation mode",
                    "Custom AI training",
                    "API access",
                    "White-label options",
                    "Dedicated support"
                ]
            }
        ]
    }
