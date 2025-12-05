export default function BillingPage() {
  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold mb-8">Billing & Subscription</h1>
      
      <div className="max-w-2xl">
        <div className="border rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold mb-2">Current Plan</h2>
          <p className="text-2xl font-bold text-primary">Free Trial</p>
          <p className="text-sm text-muted-foreground mt-2">
            Billing integration will be available in Sprint 5
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="border rounded-lg p-6">
            <h3 className="font-semibold mb-2">Starter</h3>
            <p className="text-3xl font-bold mb-4">$29<span className="text-sm font-normal">/mo</span></p>
            <ul className="space-y-2 text-sm">
              <li>✓ 100 documents</li>
              <li>✓ 1,000 chat messages</li>
              <li>✓ 5 team members</li>
            </ul>
          </div>

          <div className="border rounded-lg p-6 border-primary">
            <h3 className="font-semibold mb-2">Pro</h3>
            <p className="text-3xl font-bold mb-4">$99<span className="text-sm font-normal">/mo</span></p>
            <ul className="space-y-2 text-sm">
              <li>✓ Unlimited documents</li>
              <li>✓ Unlimited chat messages</li>
              <li>✓ Unlimited team members</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
