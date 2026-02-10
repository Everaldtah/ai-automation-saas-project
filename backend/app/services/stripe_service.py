from typing import Dict, Any, Optional
import stripe
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.models import User, SubscriptionTier


class StripeService:
    """Service for Stripe billing integration"""
    
    def __init__(self):
        stripe.api_key = settings.stripe_secret_key
        self.price_ids = {
            SubscriptionTier.BASIC: settings.stripe_basic_price_id,
            SubscriptionTier.PRO: settings.stripe_pro_price_id,
            SubscriptionTier.AUTOMATION: settings.stripe_automation_price_id
        }
    
    def create_customer(self, user: User) -> str:
        """Create Stripe customer for user"""
        customer = stripe.Customer.create(
            email=user.email,
            name=user.full_name or user.email,
            metadata={
                "user_id": user.id
            }
        )
        return customer.id
    
    def create_checkout_session(
        self,
        user: User,
        tier: SubscriptionTier
    ) -> Dict[str, str]:
        """Create Stripe checkout session for subscription"""
        # Create customer if not exists
        if not user.stripe_customer_id:
            customer_id = self.create_customer(user)
            user.stripe_customer_id = customer_id
        
        price_id = self.price_ids.get(tier)
        if not price_id:
            raise ValueError(f"No price ID configured for tier: {tier}")
        
        session = stripe.checkout.Session.create(
            customer=user.stripe_customer_id,
            payment_method_types=["card"],
            line_items=[{
                "price": price_id,
                "quantity": 1
            }],
            mode="subscription",
            success_url=f"{settings.app_url}/settings?success=true",
            cancel_url=f"{settings.app_url}/settings?canceled=true",
            metadata={
                "user_id": user.id,
                "tier": tier.value
            }
        )
        
        return {
            "session_id": session.id,
            "url": session.url
        }
    
    def create_portal_session(self, user: User) -> str:
        """Create Stripe customer portal session"""
        if not user.stripe_customer_id:
            raise ValueError("User has no Stripe customer ID")
        
        session = stripe.billing_portal.Session.create(
            customer=user.stripe_customer_id,
            return_url=f"{settings.app_url}/settings"
        )
        
        return session.url
    
    def handle_webhook(self, payload: bytes, sig_header: str) -> Dict[str, Any]:
        """Handle Stripe webhook events"""
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.stripe_webhook_secret
            )
        except ValueError:
            raise ValueError("Invalid payload")
        except stripe.error.SignatureVerificationError:
            raise ValueError("Invalid signature")
        
        event_type = event["type"]
        data = event["data"]["object"]
        
        result = {
            "event_type": event_type,
            "handled": False
        }
        
        if event_type == "checkout.session.completed":
            # Subscription created
            metadata = data.get("metadata", {})
            user_id = int(metadata.get("user_id", 0))
            tier = metadata.get("tier")
            
            result["user_id"] = user_id
            result["tier"] = tier
            result["subscription_id"] = data.get("subscription")
            result["handled"] = True
            
        elif event_type == "invoice.payment_succeeded":
            # Payment succeeded
            subscription_id = data.get("subscription")
            result["subscription_id"] = subscription_id
            result["handled"] = True
            
        elif event_type == "customer.subscription.deleted":
            # Subscription cancelled
            subscription_id = data.get("id")
            result["subscription_id"] = subscription_id
            result["handled"] = True
            
        elif event_type == "customer.subscription.updated":
            # Subscription updated
            subscription_id = data.get("id")
            status = data.get("status")
            result["subscription_id"] = subscription_id
            result["status"] = status
            result["handled"] = True
        
        return result
    
    def get_subscription(self, subscription_id: str) -> Optional[Dict[str, Any]]:
        """Get subscription details from Stripe"""
        try:
            subscription = stripe.Subscription.retrieve(subscription_id)
            return {
                "id": subscription.id,
                "status": subscription.status,
                "current_period_end": subscription.current_period_end,
                "cancel_at_period_end": subscription.cancel_at_period_end,
                "items": [
                    {
                        "price_id": item.price.id,
                        "product_id": item.price.product
                    }
                    for item in subscription.items.data
                ]
            }
        except stripe.error.StripeError:
            return None
    
    def cancel_subscription(self, subscription_id: str, at_period_end: bool = True) -> bool:
        """Cancel a subscription"""
        try:
            if at_period_end:
                stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
            else:
                stripe.Subscription.delete(subscription_id)
            return True
        except stripe.error.StripeError:
            return False
