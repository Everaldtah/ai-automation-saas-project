import { useEffect, useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import { Badge } from '@/components/ui/badge';
import { settingsApi, billingApi } from '@/lib/api';
import { UserSettings, SubscriptionData, PricingPlan } from '@/types';
import { 
  Save, Loader2, ExternalLink, Brain, Mail, Building2,
  CreditCard, CheckCircle, AlertCircle 
} from 'lucide-react';
import { toast } from 'sonner';

export default function Settings() {
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [subscription, setSubscription] = useState<SubscriptionData | null>(null);
  const [pricing, setPricing] = useState<PricingPlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [providers, setProviders] = useState<string[]>([]);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [settingsRes, subscriptionRes, pricingRes, providersRes] = await Promise.all([
        settingsApi.get(),
        billingApi.getSubscription(),
        billingApi.getPricing(),
        settingsApi.getLLMProviders(),
      ]);
      
      setSettings(settingsRes.data);
      setSubscription(subscriptionRes.data);
      setPricing(pricingRes.data.plans);
      setProviders(providersRes.data.available_providers);
    } catch (error) {
      console.error('Failed to fetch settings:', error);
      toast.error('Failed to load settings');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    if (!settings) return;
    
    setSaving(true);
    try {
      await settingsApi.update(settings);
      toast.success('Settings saved successfully');
    } catch (error) {
      console.error('Failed to save settings:', error);
      toast.error('Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  const handleSubscribe = async (priceId: string) => {
    try {
      const response = await billingApi.createCheckoutSession(priceId);
      window.location.href = response.data.url;
    } catch (error) {
      console.error('Failed to create checkout session:', error);
      toast.error('Failed to start checkout');
    }
  };

  const handleManageSubscription = async () => {
    try {
      const response = await billingApi.createPortalSession();
      window.location.href = response.data.url;
    } catch (error) {
      console.error('Failed to create portal session:', error);
      toast.error('Failed to open billing portal');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-slate-400" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Settings</h1>
        <p className="text-slate-600 mt-1">Configure your AI business agent</p>
      </div>

      <Tabs defaultValue="ai" className="space-y-4">
        <TabsList>
          <TabsTrigger value="ai">
            <Brain className="mr-2 h-4 w-4" />
            AI Configuration
          </TabsTrigger>
          <TabsTrigger value="email">
            <Mail className="mr-2 h-4 w-4" />
            Email
          </TabsTrigger>
          <TabsTrigger value="business">
            <Building2 className="mr-2 h-4 w-4" />
            Business
          </TabsTrigger>
          <TabsTrigger value="billing">
            <CreditCard className="mr-2 h-4 w-4" />
            Billing
          </TabsTrigger>
        </TabsList>

        {/* AI Configuration */}
        <TabsContent value="ai" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>AI Provider Settings</CardTitle>
              <CardDescription>
                Configure which AI provider to use for your business automation
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>LLM Provider</Label>
                <Select
                  value={settings?.llm_provider}
                  onValueChange={(value) => setSettings({ ...settings!, llm_provider: value })}
                >
                  <SelectTrigger className="w-[200px]">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {providers.map((provider) => (
                      <SelectItem key={provider} value={provider}>
                        {provider.charAt(0).toUpperCase() + provider.slice(1)}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <Separator />

              {/* OpenAI */}
              <div className="space-y-2">
                <Label htmlFor="openai_key">OpenAI API Key</Label>
                <Input
                  id="openai_key"
                  type="password"
                  value={settings?.openai_api_key || ''}
                  onChange={(e) => setSettings({ ...settings!, openai_api_key: e.target.value })}
                  placeholder="sk-..."
                />
              </div>

              {/* Anthropic */}
              <div className="space-y-2">
                <Label htmlFor="anthropic_key">Anthropic API Key</Label>
                <Input
                  id="anthropic_key"
                  type="password"
                  value={settings?.anthropic_api_key || ''}
                  onChange={(e) => setSettings({ ...settings!, anthropic_api_key: e.target.value })}
                  placeholder="sk-ant-..."
                />
              </div>

              {/* Local LLM */}
              <div className="space-y-2">
                <Label htmlFor="local_url">Local LLM URL (LM Studio, Ollama)</Label>
                <Input
                  id="local_url"
                  value={settings?.local_llm_url || ''}
                  onChange={(e) => setSettings({ ...settings!, local_llm_url: e.target.value })}
                  placeholder="http://localhost:1234/v1"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="local_model">Local LLM Model Name</Label>
                <Input
                  id="local_model"
                  value={settings?.local_llm_model || ''}
                  onChange={(e) => setSettings({ ...settings!, local_llm_model: e.target.value })}
                  placeholder="local-model"
                />
              </div>

              <Button onClick={handleSave} disabled={saving}>
                {saving ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Save className="mr-2 h-4 w-4" />
                )}
                Save Changes
              </Button>
            </CardContent>
          </Card>

          {/* Automation Settings */}
          <Card>
            <CardHeader>
              <CardTitle>Automation Settings</CardTitle>
              <CardDescription>
                Configure automatic actions for your AI agent
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <Label className="font-medium">Auto-Reply to Emails</Label>
                  <p className="text-sm text-slate-500">
                    Automatically send AI-generated replies
                  </p>
                </div>
                <Switch
                  checked={settings?.auto_reply_enabled}
                  onCheckedChange={(checked) => 
                    setSettings({ ...settings!, auto_reply_enabled: checked })
                  }
                />
              </div>

              <Separator />

              <div className="flex items-center justify-between">
                <div>
                  <Label className="font-medium">Auto Invoice Generation</Label>
                  <p className="text-sm text-slate-500">
                    Automatically create invoices when payment is requested
                  </p>
                </div>
                <Switch
                  checked={settings?.auto_invoice_generation}
                  onCheckedChange={(checked) => 
                    setSettings({ ...settings!, auto_invoice_generation: checked })
                  }
                />
              </div>

              <Separator />

              <div className="flex items-center justify-between">
                <div>
                  <Label className="font-medium">Weekly Reports</Label>
                  <p className="text-sm text-slate-500">
                    Receive weekly business reports via email
                  </p>
                </div>
                <Switch
                  checked={settings?.weekly_reports_enabled}
                  onCheckedChange={(checked) => 
                    setSettings({ ...settings!, weekly_reports_enabled: checked })
                  }
                />
              </div>

              <Button onClick={handleSave} disabled={saving}>
                {saving ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Save className="mr-2 h-4 w-4" />
                )}
                Save Changes
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Email Settings */}
        <TabsContent value="email" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Email Configuration</CardTitle>
              <CardDescription>
                Connect your business email for AI processing
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="imap_server">IMAP Server</Label>
                <Input
                  id="imap_server"
                  value={settings?.email_imap_server || ''}
                  onChange={(e) => setSettings({ ...settings!, email_imap_server: e.target.value })}
                  placeholder="imap.gmail.com"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="smtp_server">SMTP Server</Label>
                <Input
                  id="smtp_server"
                  value={settings?.email_smtp_server || ''}
                  onChange={(e) => setSettings({ ...settings!, email_smtp_server: e.target.value })}
                  placeholder="smtp.gmail.com"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="email_username">Email Address</Label>
                <Input
                  id="email_username"
                  type="email"
                  value={settings?.email_username || ''}
                  onChange={(e) => setSettings({ ...settings!, email_username: e.target.value })}
                  placeholder="your@email.com"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="email_password">Email Password / App Password</Label>
                <Input
                  id="email_password"
                  type="password"
                  value={settings?.email_password || ''}
                  onChange={(e) => setSettings({ ...settings!, email_password: e.target.value })}
                  placeholder="••••••••"
                />
                <p className="text-sm text-slate-500">
                  For Gmail, use an App Password instead of your regular password
                </p>
              </div>

              <Button onClick={handleSave} disabled={saving}>
                {saving ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Save className="mr-2 h-4 w-4" />
                )}
                Save Changes
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Business Settings */}
        <TabsContent value="business" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Business Information</CardTitle>
              <CardDescription>
                This information will appear on your invoices
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="business_name">Business Name</Label>
                <Input
                  id="business_name"
                  value={settings?.business_name || ''}
                  onChange={(e) => setSettings({ ...settings!, business_name: e.target.value })}
                  placeholder="Your Business Ltd"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="business_address">Business Address</Label>
                <textarea
                  id="business_address"
                  value={settings?.business_address || ''}
                  onChange={(e) => setSettings({ ...settings!, business_address: e.target.value })}
                  placeholder="123 Business Street&#10;London, UK&#10;SW1A 1AA"
                  className="w-full min-h-[100px] px-3 py-2 border rounded-md text-sm"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="business_vat">VAT Number</Label>
                <Input
                  id="business_vat"
                  value={settings?.business_vat || ''}
                  onChange={(e) => setSettings({ ...settings!, business_vat: e.target.value })}
                  placeholder="GB123456789"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="currency">Currency</Label>
                <Select
                  value={settings?.currency}
                  onValueChange={(value) => setSettings({ ...settings!, currency: value })}
                >
                  <SelectTrigger className="w-[200px]">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="GBP">GBP (£)</SelectItem>
                    <SelectItem value="USD">USD ($)</SelectItem>
                    <SelectItem value="EUR">EUR (€)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <Button onClick={handleSave} disabled={saving}>
                {saving ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Save className="mr-2 h-4 w-4" />
                )}
                Save Changes
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Billing */}
        <TabsContent value="billing" className="space-y-4">
          {/* Current Subscription */}
          <Card>
            <CardHeader>
              <CardTitle>Current Subscription</CardTitle>
              <CardDescription>
                Manage your subscription plan
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                <div>
                  <div className="flex items-center space-x-2">
                    <h3 className="text-lg font-semibold capitalize">
                      {subscription?.tier} Plan
                    </h3>
                    <Badge variant={subscription?.status === 'active' ? 'default' : 'secondary'}>
                      {subscription?.status === 'active' ? (
                        <><CheckCircle className="mr-1 h-3 w-3" /> Active</>
                      ) : (
                        <><AlertCircle className="mr-1 h-3 w-3" /> Inactive</>
                      )}
                    </Badge>
                  </div>
                  {subscription?.current_period_end && (
                    <p className="text-sm text-slate-500 mt-1">
                      Renews on {new Date(subscription.current_period_end).toLocaleDateString()}
                    </p>
                  )}
                </div>
                {subscription?.tier !== 'free' && (
                  <Button variant="outline" onClick={handleManageSubscription}>
                    <ExternalLink className="mr-2 h-4 w-4" />
                    Manage
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Pricing Plans */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {pricing.map((plan) => (
              <Card 
                key={plan.tier} 
                className={`${subscription?.tier === plan.tier ? 'border-blue-500 ring-1 ring-blue-500' : ''}`}
              >
                <CardHeader>
                  <CardTitle>{plan.name}</CardTitle>
                  <CardDescription>{plan.description}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="text-3xl font-bold">
                    £{plan.price}
                    <span className="text-sm font-normal text-slate-500">/month</span>
                  </div>
                  
                  <ul className="space-y-2">
                    {plan.features.map((feature, i) => (
                      <li key={i} className="flex items-start text-sm">
                        <CheckCircle className="mr-2 h-4 w-4 text-green-500 flex-shrink-0 mt-0.5" />
                        {feature}
                      </li>
                    ))}
                  </ul>
                  
                  {plan.price > 0 && subscription?.tier !== plan.tier && (
                    <Button 
                      className="w-full"
                      onClick={() => plan.price_id && handleSubscribe(plan.price_id)}
                    >
                      Subscribe
                    </Button>
                  )}
                  
                  {subscription?.tier === plan.tier && (
                    <Button className="w-full" variant="secondary" disabled>
                      Current Plan
                    </Button>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
