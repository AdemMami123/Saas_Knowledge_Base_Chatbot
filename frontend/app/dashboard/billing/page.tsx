export default function BillingPage() {
  return (
    <div>
      <h1 className="text-3xl font-bold mb-8">Billing & Subscription</h1>
      
      <div className="max-w-2xl">
        <div className="border rounded-lg p-6 mb-6 bg-card">
          <h2 className="text-xl font-semibold mb-2">Current Plan</h2>
          <p className="text-2xl font-bold text-primary">Free Plan</p>
          <p className="text-sm text-muted-foreground mt-2">
            Stripe billing integration will be available in a future sprint
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="border rounded-lg p-6 bg-card">
            <h3 className="font-semibold mb-2">Starter</h3>
            <p className="text-3xl font-bold mb-4">$29<span className="text-sm font-normal">/mo</span></p>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li>✓ 100 documents</li>
              <li>✓ 1,000 chat messages</li>
              <li>✓ 5 team members</li>
            </ul>
            <button className="w-full mt-4 px-4 py-2 border rounded-lg hover:bg-secondary disabled:opacity-50" disabled>
              Coming Soon
            </button>
          </div>

          <div className="border-2 border-primary rounded-lg p-6 bg-card">
            <div className="inline-block px-2 py-1 bg-primary text-primary-foreground text-xs rounded mb-2">
              Popular
            </div>
            <h3 className="font-semibold mb-2">Pro</h3>
            <p className="text-3xl font-bold mb-4">$99<span className="text-sm font-normal">/mo</span></p>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li>✓ Unlimited documents</li>
              <li>✓ Unlimited chat messages</li>
              <li>✓ Unlimited team members</li>
              <li>✓ Priority support</li>
            </ul>
            <button className="w-full mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50" disabled>
              Coming Soon
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
